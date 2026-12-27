"""String viewer: draw any script line in the game's own dialogue box.

    python -X utf8 tools/debug/view.py STAGE1B:34 STAGE1B:55-62 [--rom build/seirei_en.cue] [--out work/qa/view]
    python -X utf8 tools/debug/view.py ELEMENT/PRIM_A            every dialogue line of the file

An id is FILE:LINE (1-based line of the .MSG file) or FILE:FIRST-LAST; FILE alone means all of its dialogue lines.
The file's own setup (every line before its first dialogue line: background, window, sound) is kept, then each
asked line gets a box of its own; tools/debug/warp.lua puts this script in place of the one the game loaded.
The files come from work/disc/tree (--tree for another build's unpacked tree). --raw FILE:TEXT draws TEXT itself
with FILE's setup. One shot per box lands in --out, with a sheet. Phase 5 adds the English reader to this.
"""
import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.append(str(REPO / "tools"))
from skill import SCRIPTS  # noqa: E402

ROM = REPO / "rom" / "Seirei Shoukan - Princess of Darkness (Japan).cue"
FIRST_BOX, PER_BOX = 1200, 150  # frames: the first box is up well before this; a box finishes typing in PER_BOX


def script_path(tree, name):
    name = name.upper().removesuffix(".MSG")
    hits = [p for p in (tree / "MSG").rglob("*.MSG") if p.stem == name.split("/")[-1]]
    if len(hits) != 1:
        sys.exit(f"view.py: no script named {name} under {tree / 'MSG'}")
    return hits[0]


def scene_for(stem):
    if stem == "PROLOGUE":
        return "prologue"
    if stem.startswith("STAGE"):
        return ("intro_" if stem.endswith("A") else "after_") + stem[5:-1]
    return "element_" + stem.split("_")[0].lower()


def is_text(line):
    """A dialogue line: starts with a two-byte character, or a wait code in front of one."""
    while line[:2] in [b"W%d" % i for i in range(10)] + [b"WK"]:
        line = line[2:]
    return line[:1] >= b"\x80"


def build(tree, ids, raw):
    """(scene, script bytes, one label per box)."""
    want, stem, setup, boxes = [], None, b"", []
    for spec in ids:
        name, _, span = spec.partition(":")
        path = script_path(tree, name)
        lines = path.read_bytes().split(b"\r\n")
        if stem is None:
            stem = path.stem
            first = next(i for i, ln in enumerate(lines) if is_text(ln))
            setup = b"\r\n".join(ln for ln in lines[:first] if not ln.startswith(b'XA "PLAY"'))
        if span:
            lo, _, hi = span.partition("-")
            nums = range(int(lo), int(hi or lo) + 1)
        else:
            nums = [i + 1 for i, ln in enumerate(lines) if is_text(ln)]
        for n in nums:
            if is_text(lines[n - 1]):
                want.append(lines[n - 1])
                boxes.append(f"{path.stem}:{n}")
    if raw:
        name, _, text = raw.partition(":")
        if stem is None:
            _, data, _ = build(tree, [name], None)
            stem, setup = script_path(tree, name).stem, data.split(b"\r\ncls\r\n")[0]
        want.append(text.encode("cp932"))
        boxes.append("raw")
    if not want:
        sys.exit("view.py: no dialogue line in " + " ".join(ids))
    body = b"".join(b"\r\ncls\r\n" + ln.removesuffix(b"WK") + b"WK" for ln in want)
    return scene_for(stem), setup + body + b"\r\ncls\r\nWK\r\nend\r\n", boxes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--raw", help="FILE:TEXT")
    ap.add_argument("--rom", default=str(ROM))
    ap.add_argument("--tree", default=str(REPO / "work" / "disc" / "tree"))
    ap.add_argument("--out", default=str(REPO / "work" / "qa" / "view"))
    a = ap.parse_args(argv)
    if not a.ids and not a.raw:
        ap.error("give at least one id")
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("f*.png"):
        old.unlink()
    scene, data, boxes = build(Path(a.tree), a.ids, a.raw)
    script = out / "view.bin"
    script.write_bytes(data)
    shots = [FIRST_BOX + PER_BOX * i for i in range(len(boxes))]
    route = f"{FIRST_BOX + 2} -;" + ";".join(f"6 circle;{PER_BOX - 6} -" for _ in boxes[1:])
    run = [sys.executable, "-X", "utf8", str(REPO / "tools" / "emu_run.py"), a.rom, "--out", str(out),
           "--debugger", "--script", str(REPO / "tools" / "debug" / "warp.lua"), "--var", f"SCENE='{scene}'",
           "--var", f"VIEW='{script.as_posix()}'", "--route-str", route.rstrip(";"),
           "--shots", ",".join(map(str, shots))]
    rc = subprocess.run(run).returncode
    if rc:
        return rc
    for n, label in zip(shots, boxes):
        print(f"f{n:06d}.png  {label}")
    return subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"), str(out / "f0*.png"),
                           "--max", "16", "--out", str(out / "sheet.png")]).returncode


if __name__ == "__main__":
    sys.exit(main())
