#!/usr/bin/env python3
"""Write src/Changelog.lua again from CHANGELOG.md. A release does this by itself."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import changelog, log  # noqa: E402

if not changelog.LUA.is_file():
    log.fail(f"{changelog.LUA} not found. Make an empty one first, and add it to the .toc.")
changelog.write_lua(Path("CHANGELOG.md").read_text(encoding="utf-8"))
log.passed(f"{changelog.LUA} is written.")
