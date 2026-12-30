#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import log  # noqa: E402
from lib import changelog  # noqa: E402
from lib import toc  # noqa: E402

version, date, _ = changelog.latest()
if changelog.LUA.is_file():
    text = Path("CHANGELOG.md").read_text(encoding="utf-8")
    if changelog.LUA.read_text(encoding="utf-8") != changelog.as_lua(text, toc.ADDON):
        log.fail(f"{changelog.LUA} is not what CHANGELOG.md says. Run scripts/write-changelog-lua.py of wow-addon-ci.")
log.passed(f"Found version '{version}' with date '{date}' and non-empty release notes.")
