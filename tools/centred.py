"""Everything the original centres is centred in the English build, measured in the tours' shots with inkbox.py.

    python -X utf8 tools/centred.py

Narration pages, chapter cards and skill plates, row by row, against the original's centre line. Menus and choice rows
are left-aligned in the original too. Message windows centre themselves (tools/latin.asm); tests/test_latin.py measures
that on the game's own code.
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import menus
import tour
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import inkbox

WHITE = (255, 255, 255)
# (rect of the text, centre line in the original's shots, colour distance that still counts as ink)
PAGE = ((12, 40, 308, 150), 166, 70)
ENDING = ((20, 95, 280, 72), 157, 6)  # white text on a bright sky
CARD = ((40, 112, 240, 72), 160, 70)
PLATE = ((212, 212, 76, 12), 250, 90)
TOLERANCE = 3


def frame(path):
    im = Image.open(path).convert("RGB")
    return im if im.size == (320, 240) else im.resize((320, 240))


def ink(im, rect, diff):
    x, y, w, h = rect
    return [[all(255 - c <= diff for c in im.getpixel((x + i, y + j))) for i in range(w)] for j in range(h)]


def rows(im, rect, diff):
    """The rect cut into its text rows: [(x, y, w, h)]"""
    x, y, w, _ = rect
    out, start = [], None
    for j, on in enumerate([*map(any, ink(im, rect, diff)), False]):
        if on and start is None:
            start = j
        elif not on and start is not None:
            if j - start >= 5:  # a lone comma or dot is no row
                out.append((x, y + start, w, j - start))
            start = None
    return out


def is_card(im):
    """Parchment across the lower part of the screen, black around it."""
    parchment = all(r > 130 and 80 < g < r and b < 150 for r, g, b in (im.getpixel((x, 200)) for x in (60, 110, 160, 210, 260)))
    return parchment and max(im.getpixel((4, 200)) + im.getpixel((4, 236))) < 24


def shots():
    """[(what, shot or none, (rect, centre, diff))]"""
    out, run = [], tour.RUNS / "en"
    for name, (path, disc) in tour.scripts().items():
        stops, _ = tour.pages("en", path, disc)
        kind = ENDING if name.startswith("STAGE") else PAGE
        out += [(f"{name} {s}", run / name / f"{s}.png", kind) for s in stops.values() if s.startswith("PICTURE")]
    for n in range(1, 14):
        cards = [p for p in (run / f"STAGE{n}A").glob("hold_*.png") if is_card(frame(p))]
        # the card fades in and out: the frame with the most ink
        best = max(cards, key=lambda p: sum(map(sum, ink(frame(p), CARD[0], CARD[2]))), default=None)
        out.append((f"chapter card {n}", best, CARD))
    for name, case in menus.cases().items():
        if case.pick:
            out.append((name, menus.RUNS / "en" / name / f"{menus.file_name(case.pick[2])}.png", PLATE))
    return out


def main():
    bad = count = 0
    for what, path, (rect, centre, diff) in shots():
        found = rows(frame(path), rect, diff) if path and path.is_file() else []
        if not found or rect is CARD[0] and len(found) < 2:
            print(f"{what}: {len(found)} rows of text found")
            bad += 1
            continue
        _, _, bpp, px = inkbox.read_png(str(path))
        for r in found:
            left, right, *_ = inkbox.margins(px, bpp, r, diff, None, WHITE)
            middle = r[0] + (left + r[2] - right) / 2
            count += 1
            if abs(middle - centre) > TOLERANCE:
                print(f"{what}, row at y {r[1]}: centred on x {middle}, the original on {centre}")
                bad += 1
    print(f"centred: {count} rows measured, {bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
