"""Text coverage: every entry of script/ was shown by the built game, or is waived with a reason.

    python -X utf8 tools/cover.py       after tools/tour.py and tools/menus.py

The proof is what the game did, from the runs' logs, not what the tour meant to show:
- scripts: the script reader stood just past the message (PAGE / PART lines of tools/debug/story.lua);
- menus, battle, talk: the string the game's own text function drew (DRAWN lines of tools/debug/drawn.lua). A string
  drawn from its place in the program counts for that entry alone. One the game put together in a buffer counts for
  every entry whose text stands there as whole lines, and for the names that fill its %s.
A string has no single address (scripts are read from a file buffer), so strings.tsv gives each entry a number. The
verdict is the skill's textcover.py. Waivers: docs/text_unshown.tsv.
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import extract
import latin
import layout
import menus
import tour
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import textcover

ROOT = tour.ROOT
OUT = ROOT / "work/qa/cover"
WAIVED = ROOT / "docs/text_unshown.tsv"
FORMAT = re.compile(r"%-?\d*([sd])")
COLOUR = re.compile(r"\[(~c\d{3})\]")


def pattern(text):
    """The entry as whole lines of a drawn text; %d and %s match what the game filled in."""
    out, at = "", 0
    for m in FORMAT.finditer(text):
        out += re.escape(text[at:m.start()]) + (r" *(-?\d+) *" if m[1] == "d" else r"([^\n]+?) *")
        at = m.end()
    return re.compile(r"(?:^|(?<=\n))" + out + re.escape(text[at:]).replace("%%", "%") + r"(?=\n|$|(?<=\n))")


def plain(e):
    return COLOUR.sub(r"\1", layout.final(e)).replace("[n]", "\n")


def story(number):
    """{run: entry numbers}"""
    runs = {}
    for name, (path, _) in tour.scripts().items():
        log = (tour.RUNS / "en" / name / "log.txt").read_text("utf8", "replace")
        seen = {re.sub(r"_(part)?\d+$", "", s) for s in re.findall(r"^PA(?:GE|RT) \d+ (\S+)", log, re.M)}
        runs[f"story_{name}"] = {number[e["id"]] for e in extract.load(path) if e["id"] in seen}
    return runs


def screens(number):
    entries = {}
    for program in ("CAMP", "MAIN", "VISUAL"):
        entries[program] = [(e, plain(e), pattern(plain(e))) for e in
                            extract.load(extract.SCRIPT / f"exe/{program}.json")]
    runs = {}
    for name, case in menus.cases().items():
        program = menus.STATES[case.state][1]
        places = {latin.BASE + e["off"]: e["id"] for e, *_ in entries[program]}
        if program == "MAIN" or program == "CAMP":
            places |= {a: i for i, a in menus.name_pointers("en", program).items()}
        seen = set()
        log = (menus.RUNS / "en" / name / "log.txt").read_text("utf8", "replace")
        for address, raw in re.findall(r"^DRAWN (\w+) (\w+)", log, re.M):
            text, spot = bytes.fromhex(raw).decode("latin-1"), int(address, 16)
            if spot in places:
                seen.add(places[spot])
                continue
            filled = set()
            if program == "VISUAL":  # logged from the second letter on; "\0" keeps the rest from passing as a line
                seen |= {e["id"] for e, whole, _ in entries[program]
                         if whole[1:] == text or whole[0] != "%" and "%" in whole and pattern(whole[1:]).fullmatch(text)}
                text = "\0" + text
            for e, _, wanted in entries[program]:
                for m in wanted.finditer(text):
                    seen.add(e["id"])
                    filled |= {g.strip() for g in m.groups() if g and not g.strip().isdigit()}
            seen |= {e["id"] for e, whole, _ in entries[program] if whole.strip() in filled}
        runs[name] = {number[i] for i in seen}
    return runs


def main():
    ids = [e["id"] for path, *_ in extract.sources() for e in extract.load(path)]
    number = {i: n for n, i in enumerate(ids, 1)}
    if len(number) != len(ids):
        sys.exit("cover.py: two entries share an id")
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    strings = OUT / "strings.tsv"
    strings.write_text("".join(f"{i}\t{n:X}\n" for i, n in number.items()), "utf-8")
    for run, seen in {**story(number), **screens(number)}.items():
        (OUT / run).mkdir()
        (OUT / run / "log.txt").write_text("".join(f"TEXT {n:X}\n" for n in sorted(seen)), "utf-8")
    return textcover.report(str(OUT), str(strings), str(WAIVED))


if __name__ == "__main__":
    sys.exit(main())
