"""QA tour of the story: plays every MSG script to its end on the built disc and on the original, and shoots every page.

    python -X utf8 tools/tour.py [NAME ..] [--jobs 8] [--only en|jp]     NAME: a script (STAGE1B, PROLOGUE, PRIM_A)

Per script: a cold boot on the interpreter up to the script's load (tools/debug/warp.lua) leaves a state, then the
recompiler plays on from it with tools/debug/story.lua, about five times faster. A job whose inputs (script, pictures,
VISUAL.EXE, the Lua) are unchanged is skipped. Shots: work/qa/story_run/<en|jp>/<NAME>/<message id>.png, plus
hold_*.png wherever the script waits on a picture. Exit 1 unless every page of every script was reached on both discs.
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import build
import extract
import latin
import layout
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

ROOT = build.ROOT
RUNS = ROOT / "work/qa/story_run"
ROMS = {"en": build.OUT.with_suffix(".cue"), "jp": build.CUE}
PICTURES = ("VISUAL/NA", "VISUAL/TITLE", "VISUAL/STAFF")
LUA = [ROOT / "tools/debug/warp.lua", ROOT / "tools/debug/story.lua"]


def scene(stem):
    if stem == "PROLOGUE":
        return "prologue"
    if stem.startswith("STAGE"):
        return ("intro_" if stem.endswith("A") else "after_") + stem[5:-1]
    return "element_" + stem.split("_")[0].lower()


def disc_file(rom, path):
    new = build.DISC / "patched" / build.OUT.stem / path
    return (new if rom == "en" and new.is_file() else build.DISC / "tree" / path).read_bytes()


def scripts():
    """{NAME: (script file, disc path)}"""
    return {p.stem: (p, disc) for p, disc, _ in extract.sources() if disc.endswith(".MSG")}


def pages(rom, path, disc):
    """({offset just past each WK: page name}, offset of the script's end). Fails when an entry isn't in the file."""
    data, at, stops = disc_file(rom, disc), 0, {}
    for e in extract.load(path):
        raw = latin.encode(layout.final(e)) if rom == "en" else b"\r\n".join(extract.msg_encode(e["jp"]))
        start = data.find(raw, at)
        if start < 0:
            sys.exit(f"tour.py: {e['id']} isn't in the {rom} disc's {disc}: build first")
        at = start + len(raw)
        # only bytes at a code's place: a Japanese character can hold 0x57 or 0x4B
        found, size = [], 0
        for i, part in enumerate(latin.CONTROL.split(layout.final(e) if rom == "en" else e["jp"])):
            size += 2 if part == "n" and i % 2 else len(part if i % 2 or rom == "en" else part.encode("cp932"))
            if i % 2 and part == "WK":
                found.append(size)
        for n, end in enumerate(found):
            stops[start + end] = e["id"] + (f"_{n + 1}" if len(found) > 1 else "")
    spare = [m.end() for m in re.finditer(rb"(?<=\r\n)WK(?=\r\n)", data) if m.end() not in stops]
    stops.update({o: f"PICTURE-{n:02}" for n, o in enumerate(spare, 1)})  # narration: a picture, then a button
    last = data.rfind(b"\r\nend")
    return stops, last if last > 0 else len(data) - 2


def passing(path, disc):
    """{offset: shot name} for the English rows that have left the three-row window when the message's button wait
    comes: the end of rows 3, 5, 7 .. of a longer page (the last letter of the lowest row shows only once the window
    scrolls, so the shots overlap by a row), and the end of a page that a [cls] wipes.
    Also the end of a message without a button wait."""
    data, at, out = disc_file("en", disc), 0, {}
    for e in extract.load(path):
        raw = latin.encode(layout.final(e))
        spot = data.find(raw, at)
        at, row, part, after_cls = spot + len(raw), 0, 0, False
        text = re.sub(r"(?<=\[WK\])\[cls\]$", "", layout.final(e))
        for i, token in enumerate(latin.CONTROL.split(text)):
            code = i % 2 == 1
            if code and token == "n" and not after_cls:
                row += 1
            if code and (token == "cls" or token == "n" and not after_cls and row % 2 and row > 1):
                part += 1
                out[spot] = f"{e['id']}_part{part}"
            if code and token == "cls":
                row = 0
            after_cls = token == "cls" if code or token else after_cls
            spot += 2 if code and token == "n" else len(token)
        if "[WK]" not in text:  # no button at all: the script goes on by itself
            out[spot] = e["id"]
    return out


def key(rom, name, path, disc):
    h = hashlib.sha1()
    files = [disc, "BIN/VISUAL.EXE"]
    files += sorted(p.relative_to(build.DISC / "tree").as_posix() for d in PICTURES
                    for p in (build.DISC / "tree" / d).glob("*.TIM"))
    for f in files:
        h.update(disc_file(rom, f))
    for f in LUA:
        h.update(f.read_bytes())
    if rom == "en" and (parts := passing(path, disc)):
        h.update(repr(parts).encode())
    return h.hexdigest()


def play(job, table):
    rom, name = job.split("/")
    out = RUNS / job
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    state, boot = out / "start.sstate", out / "boot"
    base = [sys.executable, "-X", "utf8", str(ROOT / "tools/emu_run.py"), str(ROMS[rom])]
    rc = run_cmd([*base, "--out", str(boot), "--debugger", "--frames", "3000", "--script", str(LUA[0]),
                  "--var", f"SCENE='{scene(name)}'", "--var", "STOP_AT_SCRIPT=1", "--state-out", str(state)],
                 out / "boot.txt", 300)
    gp = re.search(r"^GP (\w+)", (boot / "log.txt").read_text("utf8", "replace"), re.M) if not rc else None
    if not gp:
        return rc or 1
    stops, last = pages(rom, *table[name])
    parts = passing(*table[name]) if rom == "en" else {}
    marks = out / "stops.lua"
    marks.write_text("STOPS = {" + ", ".join(f'[{o}] = "{s}"' for o, s in stops.items()) +
                     "}\nPASSING = {" + ", ".join(f'[{o}] = "{s}"' for o, s in parts.items()) +
                     f"}}\nLAST = {last}\nREADER_GP = 0x{gp[1]}\n", encoding="utf-8")
    skill_emu = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(ROMS[rom])]
    rc = run_cmd([*skill_emu, "--out", str(out), "--state-in", str(state), "--frames", "60000", "--stall", "120",
                  "--script", str(marks), "--script", str(LUA[1])], out / "play.txt", 900)
    state.unlink(missing_ok=True)
    missed = [s for s in [*stops.values(), *parts.values()] if not (out / f"{s}.png").is_file()]
    if missed:
        print(f"{job}: {len(missed)} of {len(stops) + len(parts)} pages not reached, first {missed[0]}", flush=True)
    return rc or int(bool(missed))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--only", choices=list(ROMS))
    a = ap.parse_args()
    table = scripts()
    names = [n.upper() for n in a.names] or list(table)
    if bad := [n for n in names if n not in table]:
        ap.error(f"no script {', '.join(bad)}")
    size = {n: len(disc_file("jp", table[n][1])) for n in names}
    jobs = [f"{rom}/{n}" for rom in ([a.only] if a.only else ROMS) for n in names]
    jobs.sort(key=lambda j: -size[j.split("/")[1]])  # the longest first, so none is left running alone
    done = run_pool(jobs, lambda j: play(j, table), workers=a.jobs, marker=lambda j: RUNS / j / "done",
                    key=lambda j: key(*j.split("/"), *table[j.split("/")[1]]))
    failed = [j for j, result in done.items() if result.startswith("FAIL")]
    print(f"story tour: {len(jobs) - len(failed)}/{len(jobs)} ok" + "".join(f"\n  FAILED {j}" for j in failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
