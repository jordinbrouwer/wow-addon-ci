"""Read CHANGELOG.md, and write its releases as Lua for the addon to show."""
import datetime
import re
from pathlib import Path

from lib import log

LUA = Path("src/Changelog.lua")
KINDS = {"Added": "New"}
RELEASE = re.compile(r"^## \[(\d+\.\d+\.\d+)(?: \((\d{4}-\d{2}-\d{2})\))?\].*$", re.M)


def latest(path="CHANGELOG.md"):
    """(version, date, notes) of the newest release; fails if it is invalid."""
    path = Path(path)
    if not path.is_file():
        log.fail(f"{path} not found.")
    text = path.read_text(encoding="utf-8")
    if not re.search(r"^## \[Unreleased\]", text, re.M):
        log.fail("Missing Unreleased header.")
    releases = list(RELEASE.finditer(text))
    invalid = [m.group(0) for m in releases if not m.group(2)]
    if invalid:
        log.fail("Invalid release heading format detected.\n" + "\n".join(invalid))
    if not releases:
        log.fail("Missing first semantic version header.")
    first = releases[0]
    version, date = first.group(1), first.group(2)
    if date > datetime.date.today().isoformat():
        log.fail(f"First release date '{date}' is in the future.")
    end = releases[1].start() if len(releases) > 1 else len(text)
    notes = text[first.end():end].strip("\n").rstrip()
    if not notes.strip():
        log.fail("First version section is empty.")
    return version, date, notes


def plain(text):
    """The words of a line, without its commit link, PR number and Markdown."""
    text = re.sub(r" \(\[[0-9a-f]{7,}\]\([^)]*\)\)$", "", text.strip())
    text = re.sub(r" \(#\d+\)(?=\.?$)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return text.replace("**", "").replace("`", "")


def quoted(text):
    # A | starts a colour or a picture in the game; || is the character itself.
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("|", "||") + '"'


def as_lua(text, addon):
    """Every release, newest first: { version, date, { { kind, words }, ... } }. Text above the sections replaces their lines."""
    found = list(RELEASE.finditer(text))
    out = [f"-- Written by the release pipeline from CHANGELOG.md.\n{addon}.Changelog = {{"]
    for i, release in enumerate(found):
        body = text[release.end():found[i + 1].start() if i + 1 < len(found) else len(text)]
        intro, *sections = re.split(r"^### +", body, flags=re.M)
        lines = [("New", " ".join(intro.split()))] if intro.strip() else []
        if not lines:
            for section in sections:
                name, _, rest = section.partition("\n")
                kind = KINDS.get(name.strip(), name.strip())
                lines += [(kind, line) for line in re.findall(r"^- (.+)$", rest, re.M)]
        date = datetime.date.fromisoformat(release.group(2))
        out.append(f'  {{ "{release.group(1)}", "{date.day} {date:%b %Y}", {{')
        out += [f"    {{ {quoted(kind)}, {quoted(plain(line))} }}," for kind, line in lines]
        out.append("  } },")
    return "\n".join(out) + "\n}\n"


def write_lua(text):
    """Only for an addon that has src/Changelog.lua."""
    if LUA.is_file():
        from lib import toc  # needs an addon in the current folder

        LUA.write_text(as_lua(text, toc.ADDON), encoding="utf-8")
