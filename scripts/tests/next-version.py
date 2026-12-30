#!/usr/bin/env python3
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import log  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "next-version.py"


fail = log.fail
# The pipeline sets ADDON to the addon it runs for; the repository made here has its own.
ENV = {name: value for name, value in os.environ.items() if name != "ADDON"}


with tempfile.TemporaryDirectory() as tmp:
    repo = Path(tmp)

    def git(*args):
        return subprocess.run(["git", "-C", tmp, "-c", "user.name=check", "-c", "user.email=check@example.com", *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(message, *extra):
        git("commit", "-q", "--allow-empty", "-m", message, *extra)

    def src_commit(message, *paths):
        (repo / "src").mkdir(exist_ok=True)
        with open(repo / "src" / "a.lua", "a") as f:
            f.write(message + "\n")
        git("add", "src", *paths)
        commit(message)
        return git("rev-parse", "HEAD")

    def nxt(*args):
        run = subprocess.run([sys.executable, str(SCRIPT), "--date", "2026-01-02", *args], cwd=tmp, env=ENV, capture_output=True, text=True)
        return run.returncode, run.stdout.strip()

    git("init", "-q")
    (repo / "CHANGELOG.md").write_text(
        "# Changelog\n\n## [Unreleased](https://github.com/o/r/compare/1.0.0...main)\n\n### Changed\n- Written by hand.\n\n"
        "## [1.0.0 (2026-01-01)](https://github.com/o/r/releases/tag/1.0.0)\n\nFirst release.\n"
    )
    git("add", "CHANGELOG.md")
    commit("chore: init")
    git("tag", "1.0.0")

    (repo / "src").mkdir()
    (repo / "src" / "Test.toc").write_text("## Version: 1.0.0\n")
    lua = repo / "src" / "Changelog.lua"
    lua.write_text("")
    feat = src_commit("feat(ui): add dark mode")
    fix = src_commit("fix: crash on load")
    changelog = (repo / "CHANGELOG.md").read_text()
    (repo / "CHANGELOG.md").write_text(changelog.replace("- Written by hand.\n", "- Written by hand.\n- Also by hand.\n"))
    src_commit("feat: writes its own changelog lines", "CHANGELOG.md")
    commit("docs: typo")
    commit("chore: tidy")

    if nxt() != (0, "1.1.0"):
        fail("feat + fix should release 1.1.0.")
    changelog = (repo / "CHANGELOG.md").read_text()
    expected = (
        "## [Unreleased](https://github.com/o/r/compare/1.1.0...main)\n\n"
        "## [1.1.0 (2026-01-02)](https://github.com/o/r/releases/tag/1.1.0)\n\n"
        f"### Added\n- Add dark mode. ([{feat[:7]}](https://github.com/o/r/commit/{feat}))\n\n"
        "### Changed\n- Written by hand.\n- Also by hand.\n\n"
        f"### Fixed\n- Crash on load. ([{fix[:7]}](https://github.com/o/r/commit/{fix}))\n\n"
        "## [1.0.0 (2026-01-01)]"
    )
    if expected not in changelog:
        fail(f"Unexpected CHANGELOG.md:\n{changelog}")
    if "Writes its own" in changelog:
        fail("A commit that edits CHANGELOG.md must not get a commit line too.")
    if "Typo" in changelog or "Tidy" in changelog:
        fail("docs/chore commits must not be listed.")

    expected = (
        "-- Written by the release pipeline from CHANGELOG.md.\nTest.Changelog = {\n"
        '  { "1.1.0", "2 Jan 2026", {\n'
        '    { "New", "Add dark mode." },\n    { "Changed", "Written by hand." },\n'
        '    { "Changed", "Also by hand." },\n    { "Fixed", "Crash on load." },\n  } },\n'
        '  { "1.0.0", "1 Jan 2026", {\n    { "New", "First release." },\n  } },\n}\n'
    )
    if lua.read_text() != expected:
        fail(f"Unexpected Changelog.lua:\n{lua.read_text()}")

    commit("chore: release 1.1.0", "-a")
    if "src/Changelog.lua" not in git("show", "--name-only", "--format="):
        fail("The release commit must have Changelog.lua in it.")
    git("tag", "1.1.0")
    commit("ci: nothing to release")
    if nxt() != (0, ""):
        fail("Only ci/chore commits should not release.")
    if nxt("--bump", "patch")[0] == 0:
        fail("A forced bump with empty release notes should fail.")

    commit("feat: outside src only")
    if nxt() != (0, ""):
        fail("Commits that do not touch src/ should not release.")

    src_commit("feat!: drop the old API")
    if nxt() != (0, "2.0.0"):
        fail("A breaking change should release 2.0.0.")

from lib import changelog  # noqa: E402

line = changelog.plain('Use `/x|y` or **"z"**, see [docs](https://a.b) (#12). ([abcdef1](https://github.com/o/r/commit/abcdef1))')
if changelog.quoted(line) != '"Use /x||y or \\"z\\", see docs."':
    fail(f"Unexpected Lua text: {changelog.quoted(line)}")

log.passed("Version bumps and changelog sections follow the commits.")
