"""Model settings for the test scripts."""
import json
import tomllib
import urllib.request
from pathlib import Path


def config() -> dict:
    """The game's settings, but if a running game already has the model loaded, borrow it rather than unload it."""
    cfg = tomllib.loads((Path(__file__).resolve().parent.parent / "config.toml").read_text())
    try:
        with urllib.request.urlopen(cfg["llm"]["base_url"] + "/models", timeout=2) as r:
            if any(m["id"] == "silver-tongue" for m in json.load(r)["data"]):
                cfg["llm"].update(provider="external", model="silver-tongue")
    except OSError:
        pass
    return cfg
