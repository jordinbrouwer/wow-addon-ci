#!/usr/bin/env python3
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import log  # noqa: E402

SCRIPTS = Path(__file__).resolve().parents[1]

with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)

    def git(*args):
        subprocess.run(["git", "-C", tmp, "-c", "user.name=check", "-c", "user.email=check@example.com", *args],
                       check=True, capture_output=True)

    def script(path, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / path), *args], cwd=tmp, capture_output=True, text=True,
                              env={**os.environ, "ADDON": "Demo"})

    def release(tag, **files):
        for name, data in files.items():
            path = repo / {"tga": "src/Demo.tga", "png": "docs/avatar.png"}[name]
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        git("add", "-A")
        git("commit", "-q", "--allow-empty", "-m", tag)
        git("tag", tag)
        lines = script("curseforge-information/compare.py", tag).stdout.splitlines()
        return [line.split("avatar ")[1] for line in lines if "CHANGED: avatar" in line]

    def png(width, height):
        return b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + width.to_bytes(4, "big") + height.to_bytes(4, "big")

    git("init", "-q")
    (repo / "src").mkdir()
    (repo / "src/Demo.toc").write_text("## Interface: 120100\n")
    release("1.0.0", tga=b"one")
    got = [release("1.0.1", tga=b"two"), release("1.0.2"), release("1.0.3", png=png(512, 512)), release("1.0.4", tga=b"three")]
    if got != [["src/Demo.tga"], [], ["docs/avatar.png"], []]:
        log.fail(f"docs/avatar.png should win over the .tga, and only be listed when it changed (got {got}).")

    script("curseforge-information/convert-avatar.py", "docs/avatar.png", "out.png")
    if (repo / "out.png").read_bytes() != png(512, 512):
        log.fail("A PNG avatar should be copied as it is.")

    for size, ok in (((512, 512), True), ((64, 64), False), ((512, 256), False)):
        (repo / "docs/avatar.png").write_bytes(png(*size))
        if (script("checks/smoke.py").returncode == 0) != ok:
            log.fail(f"smoke should {'pass' if ok else 'fail'} on an avatar of {size[0]}x{size[1]}.")

log.passed("The CurseForge avatar comes from docs/avatar.png, or else from the .tga.")
