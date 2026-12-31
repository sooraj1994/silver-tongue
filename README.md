# Silver Tongue

A pixel-art fantasy shopkeeping game you play by talking. Townsfolk, adventurers and nobles, each with
their own accent, come to buy and sell; haggle out loud to keep your shop in profit. All AI runs on this machine.

    ./play.sh

The first run downloads the speech models (about 800 MB) if they are missing. Ctrl+C closes the shop and unloads the model.

| Key | |
|---|---|
| hold **Space** | talk |
| **Enter** | type instead |
| **E** | shake hands at the price shown (or just say "deal") |
| **M** | mute |
| click the shelf | show a buyer something else |

## Tips (spoilers)

- Ask customers why they came. An argument that fits their situation or temperament moves their price; repeating yourself doesn't.
- Every price haggled wears down patience. Insults wear it down faster.
- Fair deals bring better customers. Fleecing people and turning them away does the opposite. The game never shows you this score.
- When someone wants a thing you don't stock, offer something else by name or click it on the shelf.
- Ask for far more than a buyer can pay and they may storm out. At three times their limit they always do.
- If a seller's story sounds thin, the goods may be stolen.
- Miss the rent two nights running and the shop is gone.

## How it works

    microphone -> Whisper (CPU) -> LLM judges the line -> rules engine decides -> LLM speaks in character -> Kokoro voice (CPU)

- `game/engine.py` holds every number: values, hidden price limits, patience, reputation, rent. The LLM never sets a price,
  so customers can't be tricked into absurd deals.
- `game/ai.py` has the prompts and the three models. `game/data.py` has items, ranks (with the reputation and budget range of each), personalities and news.
- `game/accents.py` has the accents: a dialect, sound changes and voices for each homeland. `ROLES` in `game/data.py` picks
  who can visit; add `"army"` to bring soldiers in.
- `server.py` serves the page on localhost only. `static/` is the game window; the art is drawn in code.
- `config.toml` chooses the LLM and Whisper size. Any OpenAI-compatible server works, including Ollama.
- The save is `saves/shop.json`.

## Tests

    uv run pytest                                  # rules and economy simulation, about a second
    uv run python tests/eval_ai.py                 # judgement and dialogue with the real models
    uv run python tests/eval_accents.py wavs/      # every accent stays clear; saves samples to listen to
    uv run python tests/e2e_browser.py shots/      # a full day in headless Chrome with a fake microphone

Fonts: Pixelify Sans and VT323, both under the SIL Open Font License (see `static/fonts`).
