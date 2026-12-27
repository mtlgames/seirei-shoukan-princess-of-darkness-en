"""What the built disc changes, read back from the image itself: exit 1 on any write outside the allowed places.

    python -X utf8 tools/discdiff.py [build/seirei_en.cue]

Unpacks the image with dumpsxiso and compares it with the original tree: the same files, the same system area and CD
audio, and only the files of build.edits() differ, each holding exactly the bytes the build meant. Inside them:
MSG: only extracted text lines and narration sprite lines changed. EXE: same size, and only string slots, the pointer
words of relocated strings and the bytes tools/latin.asm writes changed. TIM: same size and same block headers.
"""
import difflib
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import extract
import latin

VERIFY = build.DISC / "verify"


def asm_bytes(name, size):
    """File offsets tools/latin.asm writes in this overlay: assembled onto all-00 and all-FF images."""
    lookup, draw = latin.HOOKS[name]
    out = set()
    for fill in (0, 255):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "game.exe"
            path.write_bytes(bytes([fill]) * size)
            (path.parent / "latin.bin").write_bytes(latin.FONT)
            cmd = [ROOT / "tools/armips/armips.exe", ROOT / "tools/latin.asm", "-strequ", "overlay", path.name]
            for key, val in (("visual", int(not draw)), ("lookup", lookup), ("draw", draw)):
                cmd.extend(["-definelabel", key, hex(val)])
            subprocess.run(cmd, cwd=tmp, check=True)
            out |= {i for i, b in enumerate(path.read_bytes()) if b != fill}
    return out


def msg_problems(old, new, entries):
    a, b = old.split(b"\r\n"), new.split(b"\r\n")
    text = {i for e in entries for i in range(e["line"], e["line"] + e["count"])}
    bad = []
    for tag, i1, i2, _, _ in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        outside = [i for i in range(i1, i2) if i not in text and not a[i].startswith(b"ISPRITE")]
        if outside or (i1 == i2 and i1 not in text and i1 - 1 not in text):
            bad.append(f"{tag} at original line {i1 + 1}: {a[i1:i2][:3]}")
    return bad


def exe_problems(data, new, entries, allowed):
    """allowed: offsets the engine patch writes; the entries' slots and their pointer words are added here."""
    if len(data) != len(new):
        return [f"size {len(new)}, was {len(data)}"]
    allowed = set(allowed)
    refs = extract.references(data)
    for e in entries:
        allowed.update(range(e["off"], e["off"] + e["room"]))
        if len(extract.exe_encode(e["en"])) >= e["room"]:  # relocated: its pointers move
            for p in refs.get(e["off"], []):
                allowed.update(range(p, p + 4))
    bad = [i for i, (x, y) in enumerate(zip(data, new)) if x != y and i not in allowed]
    return [f"{len(bad)} bytes outside the allowed places, first at {[hex(i) for i in bad[:8]]}"] if bad else []


def tim_shape(data):
    """(size, flags and each block's length and rectangle) of a TIM."""
    flags = struct.unpack_from("<I", data, 4)[0]
    at, blocks = 8, []
    for _ in range(2 if flags & 8 else 1):
        blocks.append(data[at:at + 12])
        at += struct.unpack_from("<I", data, at)[0]
    return len(data), flags, blocks


def unpack(cue):
    shutil.rmtree(VERIFY, ignore_errors=True)
    rel = VERIFY.relative_to(ROOT).as_posix()
    build.tool("dumpsxiso", "-x", f"{rel}/tree", "-s", f"{rel}/layout.xml", cue.relative_to(ROOT).as_posix())
    return VERIFY / "tree"


def files(tree):
    return {p.relative_to(tree).as_posix(): p for p in tree.rglob("*") if p.is_file()}


def compare(cue):
    build.unpack()
    want = build.edits()
    old, new = files(build.DISC / "tree"), files(unpack(cue))
    problems = [f"{n}: only on one disc" for n in sorted(old.keys() ^ new.keys())]
    sources = {disc: (path, data) for path, disc, data in extract.sources()}
    changed = 0
    for name in sorted(old.keys() & new.keys()):
        a, b = old[name].read_bytes(), new[name].read_bytes()
        if a == b:
            if name in want and want[name] != a:
                problems.append(f"{name}: the build's change is not on the disc")
            continue
        changed += 1
        if name not in want:
            problems.append(f"{name}: changed, but the build doesn't edit it")
            continue
        if b != want[name]:
            problems.append(f"{name}: not the bytes the build made")
        if name in sources:
            entries = extract.load(sources[name][0])
            if name.endswith(".MSG"):
                found = msg_problems(a, b, entries)
            else:
                stem = Path(name).stem
                allowed = asm_bytes(stem, len(a))
                lookup = latin.HOOKS[stem][0] - latin.BASE
                if latin.HOOKS[stem][1]:  # relocated strings: the rest of the old conversion code, after the font
                    allowed |= set(range(b.index(latin.FONT) + len(latin.FONT), lookup + 0x708))
                found = exe_problems(a, b, entries, allowed)
            problems += [f"{name}: {p}" for p in found]
        elif tim_shape(a) != tim_shape(b):
            problems.append(f"{name}: TIM size or block headers changed")
    # The system area (license, boot logo) and the CD audio are outside the file tree.
    with open(build.TRACKS[0], "rb") as x, open(cue.with_suffix(".bin"), "rb") as y:
        if x.read(16 * build.SECTOR) != y.read(16 * build.SECTOR):
            problems.append("system area changed")
    audio = build.TRACKS[1].read_bytes()
    with open(cue.with_suffix(".bin"), "rb") as y:
        y.seek(-len(audio), 2)
        if y.read() != audio:
            problems.append("CD audio changed")
    return changed, len(old), problems


def main(argv):
    cue = (ROOT / argv[0]) if argv else build.OUT.with_suffix(".cue")
    changed, total, problems = compare(cue)
    for p in problems:
        print(p)
    print(f"discdiff: {changed} of {total} files changed, {len(problems)} problems")
    if not problems:
        shutil.rmtree(VERIFY, ignore_errors=True)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
