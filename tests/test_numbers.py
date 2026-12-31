import pytest

from game.ai import clean, sentences
from game.numbers import numbers, price_mismatch, settle_price


@pytest.mark.parametrize("text,want", [
    ("I'll give you 90 gold", [90]), ("ninety-five", [95]), ("one hundred and twenty gold", [120]),
    ("a hundred", [100]), ("two thousand five hundred", [2500]), ("$1,200", [1200]), ("this one is nice", []),
    ("one twenty", [120]), ("forty, no, fifty", [50 - 10, 50]), ("fifteen or sixteen", [15, 16]),
    ("three hundred forty two", [342]), ("a thousand", [1000]), ("nothing here", []), ("one gold", [1]),
])
def test_numbers(text, want):
    assert numbers(text) == want


def test_settle_price():
    assert settle_price("How about ninety?", None, "offer") == 90
    assert settle_price("How about ninety?", 19, "offer") == 90
    assert settle_price("ten more than that", 70, "offer") == 70
    assert settle_price("It's a lovely blade", 60, "chat") is None
    assert settle_price("I have 3 children", None, "chat") is None


def test_price_mismatch():
    assert not price_mismatch("Seventy-two gold, no more.", 72, {72, 90}, True)
    assert not price_mismatch("Ninety? No. 72 gold.", 72, {72, 90}, True)
    assert price_mismatch("Make it 80 gold.", 72, {72, 90}, True)
    assert price_mismatch("Nventy-two gold.", 72, {72}, True)
    assert not price_mismatch("We march in two days.", 72, {72}, False)
    assert price_mismatch("Five gold then.", 7, {7}, False)


def test_clean_and_sentences():
    assert clean('*sighs* "Fine." (grumbles) [Direction: x] Go.') == "Fine. Go."
    assert sentences("Hm. Ninety gold is far too much for that. I will give you sixty.") == [
        "Hm. Ninety gold is far too much for that.", "I will give you sixty."]
