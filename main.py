#!/usr/bin/env python3
"""Entry point for running DC-PLAY directly via `python main.py`."""

import sys

from dc_game.cli import main

if __name__ == "__main__":
    sys.exit(main())
