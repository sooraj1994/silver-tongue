"""Plays the real game in a headless browser with a fake microphone.
Needs LM Studio: uv run python tests/e2e_browser.py [screenshot folder]"""
import asyncio
import sys
import tempfile
import time
import wave
from pathlib import Path

from aiohttp import web
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import server
from game import engine
from game.engine import Game
from shared import config

PORT, SAY = 8799, "I could not let it go for that, my friend. It is the finest in town. How about sixty gold?"


async def main():
    tmp = Path(tempfile.mkdtemp())
    out = Path(sys.argv[1] if len(sys.argv) > 1 else tmp)
    out.mkdir(parents=True, exist_ok=True)
    # A day that opens with someone selling a thing worth roughly the sixty gold our recording offers.
    def suits(seed):
        g = Game(seed)
        g.new()
        g.open_shop()
        g.next_customer()
        return g.customer.side == "sell" and 45 < g.haggle.value < 80 and g.haggle.offer > 60 and g.haggle.limit < 60
    app = server.build(config(), tmp / "save.json", seed=next(n for n in range(5000) if suits(n)))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", PORT).start()
    s = app["session"]
    problems = []
    try:
        while not s.ready:
            assert not s.error, s.error
            await asyncio.sleep(.2)
        wav = await s.mouth.say(SAY, "am_michael", 1)
        voice = tmp / "mic.wav"
        voice.write_bytes(wav)
        with wave.open(str(voice)) as w:
            length, params, frames = w.getnframes() / w.getframerate(), w.getparams(), w.readframes(w.getnframes())
        with wave.open(str(voice), "wb") as w:
            w.setparams(params)
            w.writeframes(frames + bytes(params.framerate * 2))      # a second of silence between loops
        async with async_playwright() as p:
            b = await p.chromium.launch(channel="chrome", args=[
                "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                f"--use-file-for-fake-audio-capture={voice}", "--autoplay-policy=no-user-gesture-required"])
            page = await b.new_page(viewport=dict(width=1280, height=720))
            page.on("pageerror", lambda e: problems.append(f"pageerror {e}"))
            page.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
            shot = lambda n: page.screenshot(path=out / f"{n}.png")
            await page.goto(f"http://localhost:{PORT}")
            await page.wait_for_selector("#new:not([disabled])")
            await shot("1-title")
            await page.click("#new")
            await page.wait_for_selector("#morning:not([hidden])")
            await shot("2-morning")
            await page.click("#open")
            await page.wait_for_function("document.querySelector('#line').textContent.length > 8", timeout=20000)
            await page.wait_for_timeout(900)
            await shot("3-greeting")
            await page.wait_for_function("!document.querySelector('#mic').disabled")
            await page.keyboard.down("Space")
            await page.wait_for_timeout(int(length * 1000 + 1000))
            await shot("4-talking")
            await page.keyboard.up("Space")
            t = time.time()
            await page.wait_for_function("document.querySelector('#you').textContent.startsWith('You:')", timeout=20000)
            print(f"heard after {time.time() - t:.1f}s:", await page.text_content("#you"))
            before = len(s.history)
            await page.wait_for_function("!document.querySelector('#deal').disabled", timeout=20000)
            print(f"reply done after {time.time() - t:.1f}s:", s.history[-1]["content"] if s.history else "-", before)
            assert s.game.haggle.asked == 60 or s.game.haggle.agreed == 60, s.game.haggle
            await shot("5-reply")
            # from here on, every buyer wants something the shop lacks
            engine.MISSING_CHANCE = 1
            seen = set()
            # finish the day by typing, dealing and dismissing
            for turn in range(40):
                if s.game.shop.phase == "morning":
                    break
                try:
                    await page.wait_for_function("!document.querySelector('#dismiss').disabled || !document.querySelector('#morning').hidden", timeout=30000)
                except Exception:
                    problems.append("stuck")
                    await shot("stuck")
                    break
                if s.game.shop.phase == "morning":
                    break
                h = s.game.haggle
                if h and h.missing and "sub" not in seen:
                    seen.add("sub")
                    await shot("6a-missing")
                    await page.mouse.click(1280 * 30 / 384, 720 * 54 / 216)       # first thing on the shelf
                    await page.wait_for_timeout(400)
                    await page.wait_for_function("!document.querySelector('#deal').disabled", timeout=20000)
                    assert not s.game.haggle.missing
                    await page.keyboard.press("Enter")
                    await page.keyboard.type("That one costs nine thousand gold.")
                    await page.keyboard.press("Enter")
                    await page.wait_for_function("document.querySelector('#toast').textContent.includes('frustration')", timeout=20000)
                    await shot("6b-storm")
                    seen.add("storm")
                elif turn == 2:
                    await page.keyboard.press("Enter")
                    await page.keyboard.type("What brings you to town, friend?")
                    await page.keyboard.press("Enter")
                    await page.wait_for_timeout(300)
                elif await page.is_enabled("#deal"):
                    await page.keyboard.press("e")
                    await page.wait_for_timeout(500)
                    await shot(f"6-deal{turn}")
                else:
                    await page.click("#dismiss")
                    await page.click("#dismiss")
            await page.wait_for_selector("#morning:not([hidden])", timeout=15000)
            await shot("7-report")
            print("covered:", seen or "no buyer came")
            print("day", s.game.shop.day, "gold", s.game.shop.gold, "rep (hidden)", round(s.game.shop.reputation, 1))
            # sprite sheet
            await page.goto(f"http://localhost:{PORT}")
            await page.evaluate("""async () => {
              const a = await import('/static/art.js'); const D = %s;
              const c = document.createElement('canvas'); c.width = 10*98; c.height = 3*126+44; const g = c.getContext('2d');
              g.fillStyle = '#6a5a68'; g.fillRect(0,0,c.width,c.height);
              const races = ['human','elf','dwarf','halfling','orc'];
              D.looks.forEach((look, x) => { for (let y=0;y<3;y++) { const race = races[(x+y*2)%%5];
                g.drawImage(a.person({look, race, gender: (x+y)%%2?'f':'m', seed: x*31+y*7+5, skin: D.skins[race][y%%3], hair: D.hair[(x*3+y)%%8]}, {talk: y==1?1:0, blink: false, mood: [2,0,-2][y]}), x*98, y*126); } });
              D.items.forEach(([k,col], i) => g.drawImage(a.icon(k,col), 4+(i%%30)*32, 384, 28, 28));
              c.id='sheet'; c.style.cssText='position:fixed;inset:0;z-index:99;width:1280px;image-rendering:pixelated'; document.body.append(c); }""" % sheet_data())
            await page.wait_for_timeout(200)
            await shot("8-sprites")
            await b.close()
    finally:
        await runner.cleanup()
    print("problems:", problems or "none")
    sys.exit(bool(problems))


def sheet_data():
    import json
    from game import data as D
    return json.dumps(dict(looks=[r["look"] for r in D.RANKS], skins={k: v[0] for k, v in D.RACES.items()}, hair=D.HAIR,
                           items=[(v[3], v[4]) for v in D.ITEMS.values()]))


if __name__ == "__main__":
    asyncio.run(main())
