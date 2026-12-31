#!/bin/sh
# Starts Silver Tongue: models, server and game window.
cd "$(dirname "$(readlink -f "$0")")" && exec uv run --no-dev python server.py "$@"
