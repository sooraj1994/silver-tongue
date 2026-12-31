"""Finding gold amounts in speech, to double-check the language model's arithmetic."""
import re

_UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen".split())}
_TENS = {w: i * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
_BIG = {"hundred": 100, "thousand": 1000}
_TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?|[a-z]+", re.I)
_RELATIVE = re.compile(r"\b(more|less|off|extra|another|percent|half|double|twice|split|middle|discount|add|knock|between)\b|%", re.I)


def numbers(text: str) -> list[int]:
    """Every number in the text, written as digits or words, in order."""
    out, total, cur, active, prev = [], 0, 0, False, None

    def flush():
        nonlocal total, cur, active, prev
        if active:
            out.append(total + cur)
        total, cur, active, prev = 0, 0, False, None

    words = [t.lower() for t in _TOKEN.findall(text)]
    for i, w in enumerate(words):
        nxt = words[i + 1] if i + 1 < len(words) else ""
        if w[0].isdigit():
            flush()
            cur, active, prev = int(float(w.replace(",", ""))), True, "digits"
        elif w in _UNITS:
            if active and not (prev == "ten" and 0 < _UNITS[w] < 10) and prev not in ("big", "and"):
                flush()
            before = words[i - 1] if i else ""
            if w == "one" and not active and nxt not in _BIG and nxt not in ("gold", "coin", "piece") \
                    and (nxt not in _TENS or before in ("this", "that", "the")):
                continue            # "this one", "one moment"
            cur, active, prev = cur + _UNITS[w], True, "unit"
        elif w in _TENS:
            if active and prev == "unit" and cur < 10:   # "one twenty" is 120
                cur *= 100
            elif active and prev not in ("big", "and"):
                flush()
            cur, active, prev = cur + _TENS[w], True, "ten"
        elif w in _BIG and (active or (i and words[i - 1] == "a")):
            cur = max(cur, 1) * _BIG[w]
            if w == "thousand":
                total, cur = total + cur, 0
            active, prev = True, "big"
        elif w == "and" and prev == "big" and (nxt in _UNITS or nxt in _TENS):
            prev = "and"
        else:
            flush()
    flush()
    return out


def settle_price(text: str, guess: int | None, intent: str) -> int | None:
    """Reconcile the price the model thinks it heard with the numbers actually spoken."""
    said = [n for n in numbers(text) if n > 0]
    if guess is not None and guess <= 0:
        guess = None
    if _RELATIVE.search(text):
        return guess                       # "ten more than that": trust the model's sum
    if guess is not None and guess not in said:
        return said[-1] if said else None  # a price nobody said out loud is a hallucination
    if guess is None and intent == "offer" and said:
        return said[-1]
    return guess


def price_mismatch(reply: str, price: int | None, allowed: set[int], must_say: bool) -> bool:
    """True when a line of dialogue quotes gold the rules engine never approved."""
    found = numbers(reply)
    if must_say and price not in found:
        return True
    coins = set(numbers(" ; ".join(re.findall(r"[\w,\-]+(?:[ \-]\w+)?\s+(?:gold|coins?|pieces)", reply, re.I))))
    return any(n not in allowed and (n > 12 or n in coins) for n in found)
