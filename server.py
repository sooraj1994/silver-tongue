"""Silver Tongue: serves the game page and runs the shop."""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import logging
import re
import shutil
import subprocess
import tomllib
import webbrowser
from pathlib import Path

from aiohttp import WSMsgType, web

from game.ai import AIError, Ears, Mind, Mouth, sentences
from game.engine import Beat, Game, Judgement

ROOT = Path(__file__).resolve().parent
log = logging.getLogger("shop")
YES = re.compile(r"\b(deal|done|sold|agreed|accept|shake|take it|yes|yeah|aye|okay|ok|fine|alright|all right|very well)\b", re.I)


class Session:
    """One player at one counter."""

    def __init__(self, cfg, save: Path, seed=None):
        self.game = Game(seed, save)
        self.has_save = self.game.load() and self.game.shop.phase != "bankrupt"
        self.mind, self.ears, self.mouth = Mind(cfg["llm"]), Ears(cfg["speech"]["whisper"]), Mouth()
        self.ws: web.WebSocketResponse | None = None
        self.history: list[dict] = []
        self.job: asyncio.Task | None = None
        self.ready, self.error = False, None
        self.steps = dict(mind="waking", ears="waking", mouth="waking")

    # ---- plumbing ----
    async def send(self, t, **kw):
        if self.ws and not self.ws.closed:
            try:
                await self.ws.send_json(dict(t=t, **kw))
            except (ConnectionError, RuntimeError):
                pass

    async def push(self):
        await self.send("state", **self.game.view())

    async def status(self):
        await self.send("status", ready=self.ready, error=self.error, steps=self.steps, has_save=self.has_save)

    async def boot(self):
        async def one(name, part):
            try:
                await part.start()
                self.steps[name] = "ready"
            except Exception as e:
                log.exception("%s failed to start", name)
                self.steps[name] = "failed"
                self.error = str(e) if isinstance(e, AIError) else f"{name}: {e}"
            await self.status()
        await asyncio.gather(one("mind", self.mind), one("ears", self.ears), one("mouth", self.mouth))
        self.ready = all(s == "ready" for s in self.steps.values())
        await self.status()

    async def shutdown(self):
        if self.job:
            self.job.cancel()
        await self.mind.stop()

    # ---- conversation ----
    async def perform(self, beat: Beat, asked=None):
        """Have the customer say what the rules decided, sentence by sentence."""
        g = self.game
        c, h = g.customer, g.haggle
        text = await self.mind.speak_as(c, h, self.history, beat, asked)
        self.history.append({"role": "assistant", "content": text})
        await self.push()
        parts = sentences(text)
        for i, part in enumerate(parts):
            audio = await self.mouth.say(part, c.voice, c.nature["speed"], c.accent)
            await self.send("speech", text=part, first=i == 0, last=i == len(parts) - 1,
                            audio=base64.b64encode(audio).decode())
        if beat.over:
            await self.finish(g.walk_out())

    async def finish(self, result):
        await self.send("result", **result)
        self.history = []
        if self.game.day_over:
            await self.send("report", **self.game.end_day(), bankrupt=self.game.shop.phase == "bankrupt")
        await self.push()

    async def greet(self):
        if self.game.next_customer():
            self.history = []
            await self.push()
            await self.perform(self.game.opening())

    async def hear(self, audio: bytes):
        h = self.game.haggle
        if not h:
            return
        shelf = ", ".join(i.name for i in self.game.shop.stock[:6]) if h.missing else f"I'll take {h.offer} gold for it"
        hint = f"A shopkeeper haggles in gold over a {h.item.label}. {shelf}."
        text = await self.ears.hear(audio, hint)
        if not text:
            await self.send("heard", text="")
            return
        await self.listen(text)

    async def listen(self, text: str):
        g = self.game
        text = " ".join(text.split())[:400]
        if not text or not g.haggle:
            return
        await self.send("heard", text=text)
        j = await self.mind.judge(g.customer, g.haggle, self.history, text)
        log.info("player: %r -> %s", text, j)
        self.history.append({"role": "user", "content": text})
        if g.haggle.missing:
            other = g.spoken_offer(text)
            if other:
                beat = g.show(other.uid)
                if j.price is not None and not beat.over:      # "no sword, but this dagger is yours for forty"
                    beat = g.react(j)
                return await self.perform(beat, j.price)
        elif j.intent == "accept" and j.price is None and YES.search(text):
            blocked = g.can_close()
            if not blocked:
                return await self.finish(g.close_deal())
            beat = Beat("hold", f"The shopkeeper agreed but cannot go through with it ({blocked}) Tease them about it.", g.haggle.offer)
            return await self.perform(beat)
        await self.perform(g.react(j), j.price)

    async def handle(self, m: dict):
        g, t = self.game, m.get("t")
        if t == "new":
            self.history = []
            g.new()
            self.has_save = True
            await self.push()
        elif t == "continue" and self.has_save:
            await self.push()
        elif t == "open" and g.open_shop():
            await self.push()
        elif t == "cart":
            g.buy_cart(m.get("uid"))
            await self.push()
        elif t == "next":
            await self.greet()
        elif t == "text":
            await self.listen(str(m.get("text", "")))
        elif t == "deal" and g.haggle:
            why = g.can_close()
            if why:
                await self.send("toast", text=why)
            else:
                await self.finish(g.close_deal())
        elif t == "dismiss" and g.haggle:
            await self.finish(g.walk_out(dismissed=True))
        elif t == "show" and g.haggle:
            beat = g.show(m.get("uid"))
            if beat:
                self.history.append({"role": "user", "content": "Perhaps this would suit you better?"})
                await self.perform(beat)

    def busy(self): return bool(self.job and not self.job.done())

    def launch(self, coro):
        """Turns run one at a time; whatever arrives during one is dropped (the page disables its controls)."""
        if self.busy() or not self.ready:
            coro.close()
            return

        async def run():
            try:
                await coro
            except AIError as e:
                await self.send("toast", text=str(e))
            except Exception:
                log.exception("turn failed")
                await self.send("toast", text="Something went wrong. Try saying that again.")
            finally:
                await self.send("idle")
        self.job = asyncio.create_task(run())


async def socket(request: web.Request):
    # Other websites must not be able to reach the game through the player's browser.
    if request.headers.get("Origin") != f"http://{request.host}":
        raise web.HTTPForbidden()
    s: Session = request.app["session"]
    ws = web.WebSocketResponse(max_msg_size=8 << 20, heartbeat=30)
    await ws.prepare(request)
    old, s.ws = s.ws, ws
    if old and not old.closed:
        await old.close(message=b"opened elsewhere")
    await s.status()
    if s.game.haggle:            # the page was reloaded mid-haggle
        await s.push()
    if not s.busy():
        await s.send("idle")
    async for msg in ws:
        if msg.type == WSMsgType.BINARY:
            s.launch(s.hear(msg.data))
        elif msg.type == WSMsgType.TEXT:
            try:
                m = json.loads(msg.data)
            except ValueError:
                continue
            if isinstance(m, dict):
                s.launch(s.handle(m))
    return ws


@web.middleware
async def guard(request, handler):
    host = request.host.rsplit(":", 1)[0]
    if host not in ("localhost", "127.0.0.1"):
        raise web.HTTPForbidden()
    r = await handler(request)
    if not isinstance(r, web.WebSocketResponse):
        r.headers["Cache-Control"] = "no-cache"
    return r


def open_window(url):
    for name in ("google-chrome-stable", "chromium", "brave", "microsoft-edge-stable"):
        if shutil.which(name):
            subprocess.Popen([name, f"--app={url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return
    webbrowser.open(url)


def build(cfg, save, seed=None) -> web.Application:
    app = web.Application(middlewares=[guard])
    session = app["session"] = Session(cfg, save, seed)

    async def index(_): return web.FileResponse(ROOT / "static/index.html")

    async def life(app):
        boot = asyncio.create_task(session.boot())
        yield
        boot.cancel()
        await session.shutdown()
    app.cleanup_ctx.append(life)
    app.router.add_get("/", index)
    app.router.add_get("/ws", socket)
    app.router.add_static("/static", ROOT / "static")
    return app


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-window", action="store_true", help="don't open the game window")
    ap.add_argument("--port", type=int)
    ap.add_argument("--save", type=Path, default=ROOT / "saves/shop.json")
    ap.add_argument("--seed", type=int, help="replay the same customers")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    port = a.port or cfg["server"]["port"]
    app = build(cfg, a.save, a.seed)
    url = f"http://localhost:{port}"

    async def opened(_):
        print(f"\n  Silver Tongue is open at {url}  (Ctrl+C to close the shop)\n")
        if not a.no_window:
            asyncio.get_running_loop().call_later(.5, open_window, url)
    app.on_startup.append(opened)
    web.run_app(app, host="127.0.0.1", port=port, print=None)


if __name__ == "__main__":
    main()
