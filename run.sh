#!/bin/zsh
cd "$(dirname "$0")"
[ -d .venv ] || { python3 -m venv .venv && .venv/bin/pip install -q pygame-ce pynput; }
exec .venv/bin/python mapper.py
