"""Build the translated disc: build/seirei_en.bin (both tracks) + .cue.

    python -X utf8 tools/build.py              # the translation
    python -X utf8 tools/build.py --identity   # no changes: exit 1 unless the image equals the dump byte for byte

Checks the dump against rom.sha1, unpacks it to work/disc/ if that is missing, then packs it again with mkpsxiso.
edits() returns the changed files. They reach the image through `source` attributes in a generated layout, so
work/disc/tree stays the original disc: never edit it.
"""
import argparse
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom

DISC = ROOT / "work/disc"
LAYOUT = DISC / "layout.xml"
NAME = "Seirei Shoukan - Princess of Darkness (Japan)"
CUE = ROOT / f"rom/{NAME}.cue"
TRACKS = [ROOT / f"rom/{NAME} (Track {n}).bin" for n in (1, 2)]
OUT = ROOT / "build/seirei_en.bin"
SPLIT = ROOT / "build/release"
WRITES = ROOT / "build/writes"
MKPSXISO = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
SECTOR = 2352


def tool(name, *args):
    exe = MKPSXISO / f"{name}.exe"
    if not exe.is_file():
        sys.exit(f"missing {exe.relative_to(ROOT)}: restore it with the skill's fetch_emu.py mkpsxiso --version v2.30")
    # Paths stay relative to ROOT: dumpsxiso writes the one it is given into layout.xml.
    r = subprocess.run([str(exe), *args], cwd=ROOT, capture_output=True, text=True, errors="replace")
    if r.returncode:
        sys.exit(f"{name} failed ({r.returncode}):\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def unpack():
    if not LAYOUT.is_file() or not (DISC / "tree").is_dir():
        tool("dumpsxiso", "-x", "work/disc/tree", "-s", "work/disc/layout.xml", CUE.relative_to(ROOT).as_posix())


def pack(files, out):
    """Write out (.bin) and its .cue: the original disc with files ({"MSG/PROLOGUE.MSG": bytes}) replaced."""
    unpack()
    tree = ET.parse(LAYOUT)
    left = dict(files)
    new = DISC / "patched" / out.stem
    shutil.rmtree(new, ignore_errors=True)

    def walk(node, folder):
        for child in node:
            path = folder + child.get("name", "")
            if child.tag == "dir":
                walk(child, path + "/")
            elif child.tag == "file" and path in left:
                target = new / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(left.pop(path))
                child.set("source", target.relative_to(DISC).as_posix())

    walk(tree.find("track/directory_tree"), "")
    if left:
        sys.exit(f"not on the disc: {', '.join(sorted(left))}")
    layout = DISC / f"{out.stem}.xml"  # beside layout.xml: its paths resolve from its own folder
    tree.write(layout, encoding="utf-8")
    cue = out.with_suffix(".cue")
    out.parent.mkdir(parents=True, exist_ok=True)
    for old in (out, cue):
        old.unlink(missing_ok=True)  # a failed run must not leave the last image looking new
    tool("mkpsxiso", "-y", "-q", "-o", out.relative_to(ROOT).as_posix(), "-c", cue.relative_to(ROOT).as_posix(),
         layout.relative_to(ROOT).as_posix())
    if not out.is_file() or not cue.is_file():
        sys.exit(f"mkpsxiso wrote no {out.name}")


def differences(image):
    """Sector numbers where image differs from the dump's tracks joined; -1 first when the sizes differ."""
    bad = [] if image.stat().st_size == sum(t.stat().st_size for t in TRACKS) else [-1]
    at = 0
    with open(image, "rb") as new:
        for track in TRACKS:
            with open(track, "rb") as old:
                while a := old.read(SECTOR * 4096):
                    b = new.read(len(a))
                    if a != b:
                        bad += [at + i // SECTOR for i in range(0, len(a), SECTOR)
                                if a[i:i + SECTOR] != b[i:i + SECTOR]]
                    at += len(a) // SECTOR
    return bad


def edits(writes=None):
    """{disc path: new bytes} for the translation: the scripts, the EXE strings and the pictures.
    writes: a dict that gets {EXE name: every write into it} (latin.overlay)."""
    import extract  # these import this module
    import gfx
    import latin
    import layout

    out = gfx.files()
    for path, disc, data in extract.sources():
        entries = [{**e, "en": layout.final(e)} for e in extract.load(path)]
        if disc.endswith(".MSG"):
            out[disc] = gfx.show(disc, latin.script(data, entries))
        else:
            log = None if writes is None else writes.setdefault(path.stem, [])
            out[disc] = latin.overlay(path.stem, data, entries, log)
    return out


def text_files():
    """{disc path: original bytes} of every file the translation will replace: the scripts, the EXEs and the
    pictures with text."""
    unpack()
    tree = DISC / "tree"
    kinds = ("MSG/**/*.MSG", "BIN/*.EXE", "BATTLE/NAME.TIM", "VISUAL/TITLE/*.TIM", "VISUAL/NA/*.TIM", "VISUAL/STAFF/*.TIM")
    return {p.relative_to(tree).as_posix(): p.read_bytes() for p in sorted(p for k in kinds for p in tree.glob(k))}


def cue_indices(cue):
    """[(track, index, sector)] of a cue sheet, sectors counted from the start of the disc: a FILE's times are
    relative to it, so each earlier FILE's length is added."""
    found, base, size, track = [], 0, 0, 0
    for line in cue.read_text(encoding="utf-8").splitlines():
        words = line.split()
        if words[:1] == ["FILE"]:
            base += size
            size = (cue.parent / line.split('"')[1]).stat().st_size // SECTOR
        elif words[:1] == ["TRACK"]:
            track = int(words[1])
        elif words[:1] == ["INDEX"]:
            m, s, f = map(int, words[2].split(":"))
            found.append((track, int(words[1]), base + (m * 60 + s) * 75 + f))
    return found


def identity():
    """Repack with every file the translation touches replaced by its own bytes, so the replacement path is the one
    under test. Returns the problems; none means both tracks and the track positions equal the dump's."""
    out = ROOT / "build/identity.bin"
    pack(text_files(), out)
    bad = differences(out)
    problems = [f"{len(bad)} sectors differ {bad[:20]}"] if bad else []
    got, want = cue_indices(out.with_suffix(".cue")), cue_indices(CUE)
    if got != want:
        problems.append(f"track positions {got}, the dump's {want}")
    if not problems:  # half a gigabyte; a failed image stays for a look
        out.unlink()
        out.with_suffix(".cue").unlink()
    return problems


def split(image=OUT, out=SPLIT):
    """The release layout, as the player has the dump: a patched Track 1, the original Track 2 and the original .cue.
    image holds both tracks and its audio is Track 2 unchanged (tools/discdiff.py), so Track 1 is all before it."""
    audio = TRACKS[1].read_bytes()
    out.mkdir(parents=True, exist_ok=True)
    with open(image, "rb") as f:
        data = f.read(image.stat().st_size - len(audio))
        if f.read() != audio:
            sys.exit(f"{image.name} does not end with Track 2: not split")
    (out / TRACKS[0].name).write_bytes(data)
    (out / TRACKS[1].name).write_bytes(audio)
    shutil.copyfile(CUE, out / CUE.name)


def split_problem(image=OUT, out=SPLIT):
    """None when the release layout's two tracks joined are image, byte for byte."""
    at = 0
    with open(image, "rb") as whole:
        for track in TRACKS:
            with open(out / track.name, "rb") as part:
                while a := part.read(SECTOR * 4096):
                    if whole.read(len(a)) != a:
                        return f"{out.name}/{track.name} differs from {image.name} after byte {at}"
                    at += len(a)
        return f"{image.name} is longer than the two tracks" if whole.read(1) else None


def main():
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true")
    ap.add_argument("--split", action="store_true", help="also write build/release/, the layout the patch makes")
    ap.add_argument("--split-check", action="store_true", help="exit 1 unless build/release/ still is the built image")
    a = ap.parse_args()
    if a.split_check:
        problem = split_problem()
        print(problem or "split: the two tracks are the built image")
        return 1 if problem else 0
    check_rom.check()
    if a.identity:
        problems = identity()
        for p in problems:
            print(f"identity: {p}")
        if not problems:
            print("identity: byte-identical to the dump")
        return 1 if problems else 0
    writes = {}
    pack(edits(writes), OUT)
    WRITES.mkdir(parents=True, exist_ok=True)
    for name, rows in writes.items():  # romdiff.py --writes format, checked by discdiff.py
        (WRITES / f"{name}.txt").write_text("".join(f"{off:X} {old.hex()} {new.hex()} {by}\n"
                                                    for off, old, new, by in rows), encoding="utf-8")
    print(f"built {OUT.relative_to(ROOT).as_posix()}")
    if a.split:
        split()
        print(f"split into {SPLIT.relative_to(ROOT).as_posix()}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
