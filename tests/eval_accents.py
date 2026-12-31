"""Every accent must stay understandable, above all its prices: uv run python tests/eval_accents.py [folder for WAVs] [accent ...]"""
import asyncio
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from game.accents import ACCENTS
from game.ai import Ears, Mouth
from game.numbers import numbers

LINE = "Good morning, shopkeeper. I would rather have the better sword. Will you take forty-five gold? Seventy-two is too much for me."


async def main():
    ears, mouth = Ears("small.en"), Mouth()
    await asyncio.gather(ears.start(), mouth.start())
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    words = lambda t: re.findall(r"[a-z]+|\d+", t.lower())
    bad = 0
    for name, a in ACCENTS.items():
        if sys.argv[2:] and name not in sys.argv[2:]:
            continue
        for voice in dict.fromkeys(a["f"] + a["m"]):
            wav = await mouth.say(LINE, voice, 1, name)
            if out:
                (out / f"{name}-{voice}.wav").write_bytes(wav)
            text = await ears.hear(wav, "Haggling in gold.")
            ref = words(LINE.replace("forty-five", "45").replace("Seventy-two", "72"))
            kept = sum(w in words(text) for w in ref) / len(ref)
            ok = kept >= .7 and [n for n in numbers(text) if n > 12] == [45, 72]
            bad += not ok
            print("ok  " if ok else "POOR", f"{name:9} {voice:12} {kept:.0%}", "" if kept > .95 and ok else text)
    print("unclear:", bad)

asyncio.run(main())
