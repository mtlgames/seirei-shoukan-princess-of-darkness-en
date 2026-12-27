"""Contact sheets for the visual QA from the tour's shots: English on the left, the original on the right, one row each.

    python -X utf8 tools/sheets.py [story] [menus]          work/qa/tour/<story|pictures|menus>/*.png

Story pages are cut to the dialogue window at twice the size, twelve rows a sheet; pictures and menus stay whole
frames. The sheets are rebuilt from the shots every time, so run it after tools/tour.py and tools/menus.py: both skip
runs whose inputs did not change, and an unchanged sheet keeps its bytes (qa_gate.py then keeps its verdict).
"""
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.append(str(Path(__file__).resolve().parent))
import menus
import tour

ROOT = tour.ROOT
OUT = ROOT / "work/qa/tour"
WINDOW = (0, 168, 320, 240)
LABEL = 14


def load(path):
    im = Image.open(path).convert("RGB")
    return im if im.size == (320, 240) else im.resize((320, 240))


def blank(im):
    return max(hi - lo for lo, hi in im.getextrema()) < 24


def sheet(path, rows, zoom=2):
    """rows: [(label, English image, original image or None)]"""
    w, h = (n * zoom for n in rows[0][1].size)
    out = Image.new("RGB", (2 * w + 6, len(rows) * (h + LABEL)), (70, 0, 70))
    pen = ImageDraw.Draw(out)
    for i, (label, en, jp) in enumerate(rows):
        y = i * (h + LABEL)
        pen.text((4, y + 1), label, fill=(255, 255, 255))
        pen.text((w + 10, y + 1), "original", fill=(255, 255, 0))
        out.paste(en.resize((w, h), Image.NEAREST), (0, y + LABEL))
        if jp:
            out.paste(jp.resize((w, h), Image.NEAREST), (w + 6, y + LABEL))
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def batches(rows, size):
    return [rows[i:i + size] for i in range(0, len(rows), size)]


def held(rom, name, disc):
    """{number of command lines before it: last shot of a wait on a picture}. The commands are the same on both discs,
    the offsets are not."""
    data = tour.disc_file(rom, disc)
    best = {}
    for shot in (tour.RUNS / rom / name).glob("hold_*.png"):
        at, frames = int(shot.stem.split("_")[1], 16), int(shot.stem.split("_")[2])
        if at < len(data):
            n = sum(1 for ln in data[:at].split(b"\r\n") if re.match(rb"[A-Z]{2,}", ln) and not ln.startswith(b"W"))
            if frames > best.get(n, (0,))[0]:
                best[n] = (frames, shot)
    return {n: shot for n, (_, shot) in best.items()}


def story():
    count, seen = 0, set()
    for name, (path, disc) in tour.scripts().items():
        stops, _ = tour.pages("en", path, disc)
        en, jp = tour.RUNS / "en" / name, tour.RUNS / "jp" / name
        shown = [s for _, s in sorted((stops | tour.passing(path, disc)).items())]
        talk = [s for s in shown if not s.startswith("PICTURE")]
        rows = []
        for s in talk:
            old = jp / f"{s}.png"
            label = s if s in stops.values() else f"{s}   shot in passing: the lowest row may still lack a letter"
            rows.append((label, load(en / f"{s}.png").crop(WINDOW), load(old).crop(WINDOW) if old.is_file() else None))
        for i, part in enumerate(batches(rows, 12), 1):
            sheet(OUT / f"story/{name}_{i:02}.png", part)
        full = [(f"{name} {s}", load(en / f"{s}.png"), load(jp / f"{s}.png")) for s in stops.values() if s not in talk]
        old = held("jp", name, disc)
        for n, shot in sorted(held("en", name, disc).items()):
            im = load(shot)
            if not blank(im) and im.tobytes() not in seen:  # NOW LOADING and the empty window come up in every script
                seen.add(im.tobytes())
                full.append((f"{name} {shot.stem}", im, load(old[n]) if n in old else None))
        for i, part in enumerate(batches(full, 4), 1):
            sheet(OUT / f"pictures/{name}_{i:02}.png", part)
        count += len(rows) + len(full)
    return count


def screens():
    """The shots of tools/menus.py, cases of one kind together."""
    groups = {}
    for name, case in menus.cases().items():
        kind = re.sub(r"_?\d.*$|_as_is$", "", name) if name.startswith(("plate", "talk")) else name.split("_")[0]
        labels = [label for _, label in case.shots] + ([case.pick[2]] if case.pick else [])
        for label in labels:
            shot = f"{menus.file_name(label)}.png"
            # an unpoked talk picks its lines at random: the other disc's shot is of other lines
            dice = name.endswith("_as_is")
            groups.setdefault(kind, []).append((f"{name}: {label}", load(menus.RUNS / "en" / name / shot),
                                                None if dice else load(menus.RUNS / "jp" / name / shot)))
    for kind, rows in groups.items():
        for i, part in enumerate(batches(rows, 4), 1):
            sheet(OUT / f"menus/{kind}_{i:02}.png", part)
    return sum(map(len, groups.values()))


def main():
    only = sys.argv[1:] or ["story", "menus"]
    n = 0
    if "story" in only:
        shutil.rmtree(OUT / "story", ignore_errors=True)
        shutil.rmtree(OUT / "pictures", ignore_errors=True)
        n += story()
    if "menus" in only:
        shutil.rmtree(OUT / "menus", ignore_errors=True)
        n += screens()
    print(f"{n} shots on {len(list(OUT.rglob('*.png')))} sheets in {OUT.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    sys.exit(main())
