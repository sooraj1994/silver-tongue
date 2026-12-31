"""Accents. Each one pairs a pronunciation (an espeak dialect plus sound changes) with voices that suit it,
an invented homeland, and a light touch of vocabulary for the language model."""
from __future__ import annotations

_ROLLED = [("ɹ", "ɾ"), ("ɚ", "ɛɾ"), ("ɜː", "ɛɾ"), ("ɾɾ", "ɾ")]
_NO_TH = [("θ", "s"), ("ð", "z")]

# "tɪ" and "te" become "ti" where a clipped "forty-five" would be heard as "four to five".
# lang: espeak dialect. swap: sound changes applied in order. f/m: voices.
ACCENTS = {
    "highland": dict(home="the Highmoor", lang="en-gb-scotland", swap=[("ʉː", "uː"), ("ʉ", "ʊ"), ("te", "ti")],
                     f=["bf_emma", "bf_lily"], m=["bm_lewis", "bm_george"],
                     words="a Scottish-like lilt, with an occasional 'aye', 'wee' or 'cannae'"),
    "northern": dict(home="Millbeck", lang="en-gb-x-gbclan", swap=[], f=["bf_alice", "bf_lily"], m=["bm_daniel", "bm_fable"],
                     words="northern English plainness, with an occasional 'nowt', 'summat' or 'love'"),
    "midland": dict(home="the Black Forges", lang="en-gb-x-gbcwmd", swap=[], f=["bf_isabella", "bf_alice"], m=["bm_fable", "bm_lewis"],
                    words="a homely smith-town manner, with an occasional 'ta' or 'bab'"),
    "court": dict(home="the Royal Court", lang="en-gb-x-rp", swap=[("tɪ", "ti")], f=["bf_isabella", "bf_emma"], m=["bm_george", "bm_daniel"],
                  words="clipped, polished court speech"),
    "plains": dict(home="the Long Plains", lang="en-us", swap=[], f=["af_heart", "af_bella", "af_sarah"],
                   m=["am_michael", "am_fenrir", "am_puck"], words="an easy frontier drawl, with an occasional 'reckon' or 'howdy'"),
    "isles": dict(home="the Coral Isles", lang="en-029", swap=[], f=["af_nova", "af_kore"], m=["am_onyx", "am_adam"],
                  words="a warm, unhurried island rhythm"),
    "valois": dict(home="Valmarais", lang="en-gb", f=["ff_siwis"], m=["im_nicola", "bm_fable"],
                   swap=[*_NO_TH, ("h", ""), ("ɹ", "ʁ"), ("ɪ", "i"), ("ʌ", "ɔ"), ("tʃ", "ʃ"), ("ʧ", "ʃ"), ("dʒ", "ʒ"), ("ʤ", "ʒ")],
                   words="French-like courtesy, with an occasional 'mon ami' or 'non'"),
    "sol": dict(home="Solmar", lang="en-us", f=["ef_dora"], m=["em_alex", "em_santa"],
                swap=[*_ROLLED, ("z", "s"), ("v", "b"), ("ɪ", "i"), ("ʌ", "a"), ("æ", "a"), ("h", "x")],
                words="Spanish-like warmth, with an occasional 'amigo' or 'por favor'"),
    "lagoon": dict(home="the Lagoon Cities", lang="en-us", f=["if_sara"], m=["im_nicola"],
                   swap=[("ɹ", "r"), ("ɚ", "ɛr"), ("ɜː", "ɛr"), ("θ", "t"), ("ð", "d"), ("ɪ", "i"), ("ʌ", "a"), ("æ", "a"), ("h", "")],
                   words="Italian-like flair, with an occasional 'bella' or 'mamma mia'"),
    "steppe": dict(home="the Frost Steppe", lang="en-gb", f=["af_kore", "bf_alice"], m=["am_onyx", "am_fenrir"],
                   swap=[("ɹ", "r"), ("w", "v"), ("θ", "s"), ("ð", "z"), ("h", "x"), ("ɪ", "i"), ("æ", "ɛ")],
                   words="grave, spare phrasing that sometimes drops 'the'"),
    "spice": dict(home="the Spice Coast", lang="en-gb", f=["hf_alpha", "hf_beta"], m=["hm_omega", "hm_psi"],
                  swap=[("t", "ʈ"), ("d", "ɖ"), ("ʈʃ", "tʃ"), ("ɖʒ", "dʒ"), ("w", "ʋ"), ("v", "ʋ"), ("θ", "t"), ("ð", "d"), ("ɹ", "ɾ")],
                  words="courteous, lively phrasing"),
}

# Folk who usually, but not always, come from one place.
USUAL = {"dwarf": ("highland", "northern", "midland"), "orc": ("steppe", "isles"), "elf": ("valois", "court", "lagoon")}


def pick(rng, race: str, faction: str) -> str:
    if faction == "noble":
        return rng.choice(["court", "court", "valois", "lagoon", "sol", "steppe", "spice"])
    if race in USUAL and rng.random() < .6:
        return rng.choice(USUAL[race])
    return rng.choice([a for a in ACCENTS if a != "court"])


def pronounce(accent: str, raw: str) -> str:
    """Apply an accent's sound changes to espeak's phonemes."""
    for old, new in ACCENTS[accent]["swap"]:
        raw = raw.replace(old, new)
    return raw
