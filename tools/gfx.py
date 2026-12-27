"""English versions of the pictures with text (docs/re/graphics.md), drawn from gfx/text.json onto the disc's own TIMs.

    python -X utf8 tools/gfx.py          write gfx/out/<name>.png (what the game will show) and check every picture
    python -X utf8 tools/gfx.py check    exit 1 unless gfx/out/ is current and each text fits its picture

files() gives the build {disc path: TIM bytes}; rects() the rows each narration paragraph takes, since the scripts show
NA1, NA2 and ENDING one paragraph at a time with an ISPRITE rectangle (show() puts them into a script). Fonts: docs/fonts.md.
"""
import io
import json
import re
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import build
import latin
import layout
import tim

ROOT = build.ROOT
OUT = ROOT / "gfx/out"
TEXT = json.loads((ROOT / "gfx/text.json").read_text("utf8"))
ROW = 12  # narration row pitch
WHITE = 0x7FFF
LAST = 178  # credits rows on screen
FACE = (114, 113, 126, 127)  # in NO02
NUMBERS = "One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen".split()  # the font's 1 looks like I


def parts(data):
    """(palette words, offset of the palette, pixel bytes, their offset, width in pixels, height, bits)."""
    size, _, _, w, h = struct.unpack_from("<IHHHH", data, 8)
    pal = list(struct.unpack_from(f"<{w * h}H", data, 20))
    at = 8 + size
    _, _, _, pw, ph = struct.unpack_from("<IHHHH", data, at)
    bits = 4 if data[4] & 7 == 0 else 8
    return pal, 20, data[at + 12:at + 12 + pw * 2 * ph], at + 12, pw * 16 // bits, ph, bits


def pixels(data):
    """[[palette index]] rows."""
    _, _, raw, _, w, h, bits = parts(data)
    flat = [n for b in raw for n in (b & 15, b >> 4)] if bits == 4 else list(raw)
    return [flat[y * w:(y + 1) * w] for y in range(h)]


def pack(data, rows, pal=None):
    """data with its pixels (and palette) replaced; same size, same VRAM place."""
    old, pal_at, raw, at, w, h, bits = parts(data)
    flat = [i for row in rows for i in row]
    new = bytes(a | b << 4 for a, b in zip(flat[::2], flat[1::2])) if bits == 4 else bytes(flat)
    if len(new) != len(raw) or len(pal or old) != len(old):
        raise ValueError("picture size changed")
    out = bytearray(data)
    struct.pack_into(f"<{len(old)}H", out, pal_at, *(pal or old))
    out[at:at + len(new)] = new
    return bytes(out)


def draw(rows, x, y, text, ink, shadow=None):
    """One line in the game's own English font (tbl/latin.txt)."""
    dots = []
    for ch in text:
        at = (ord(ch) - 32) * 12
        dots += [(x + i, y + j) for j, bits in enumerate(latin.FONT[at + 1:at + 12]) for i in range(8) if bits & 128 >> i]
        x += latin.WIDTH[ch]
    if shadow is not None:
        for i, j in dots:
            for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
                if 0 <= i + a < len(rows[0]) and 0 <= j + b < len(rows):
                    rows[j + b][i + a] = shadow
    for i, j in dots:
        rows[j][i] = ink


def plates(data):
    """21 name plates of 80x16. The clean plate is the commonest value of each pixel over all of them."""
    rows = pixels(data)
    cells = [(x, y) for y in range(0, 112, 16) for x in (0, 80, 160)]
    clean = [[max(set(v), key=v.count) for i in range(80) for v in [[rows[y + j][x + i] for x, y in cells]]]
             for j in range(16)]
    # Rows of the field are one colour each: the text covers its middle on every plate, its ends on none.
    for j in range(2, 14):
        clean[j][3:77] = [clean[j][3]] * 74
    font = ImageFont.truetype(ROOT / "fonts/Tiny5.ttf", 8)
    pal = parts(data)[0]
    ink = pal.index(WHITE)
    dark = min(range(1, 15), key=lambda i: sum(tim._rgb(pal[i])))
    for (x, y), (_, name) in zip(cells, TEXT["plates"], strict=True):
        mask = Image.new("1", (80, 16))
        pen = ImageDraw.Draw(mask)
        pen.fontmode = "1"
        width = round(pen.textlength(name, font=font)) - 1
        if width > 74:
            raise ValueError(f"plate {name!r}: {width}px in 74")
        pen.text(((80 - width) // 2, 0), name, font=font, fill=1)
        # Twice the height: the Japanese letters fill the plate, and 5 rows are hard to read on a TV. The font's
        # first and last row (a dot, a descender) stay single, so the ink keeps to the field and off the gold frame.
        dots = {(i, 2 * j + k - 1) for j in range(1, 8) for i in range(80) if mask.getpixel((i, j)) for k in (0, 1)
                if 2 <= 2 * j + k - 1 < 14}
        cell = [list(r) for r in clean]
        for i, j in sorted(dots):
            if (i + 1, j) not in dots and i < 77:
                cell[j][i + 1] = dark
        for i, j in dots:
            cell[j][i] = ink
        for j in range(16):
            rows[y + j][x:x + 80] = cell[j]
    return pack(data, rows)


def parchment(cards):
    """The empty chapter card: the median of all 13, then the heading every card shares is painted over."""
    import cv2
    import numpy as np

    stack = np.stack([np.asarray(tim.decode(d)[0]) for d in cards]).astype(np.int16)
    med = np.median(stack, axis=0).astype(np.uint8)
    lum = med.sum(axis=2)
    mask = np.zeros(lum.shape, np.uint8)
    box = mask[8:112, 28:244]
    area = lum[8:112, 28:244]
    sat = (med.max(axis=2).astype(int) - med.min(axis=2))[8:112, 28:244]
    box[(area < 200) | (sat < 60)] = 255  # black outlines and white strokes; the paper is all orange
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=2)
    return Image.fromarray(cv2.inpaint(med, mask, 3, cv2.INPAINT_TELEA))


def titles(cards):
    paper = parchment(cards)
    path = ROOT / "fonts/Almendra-Bold.ttf"
    out = []
    for data, (_, name), number in zip(cards, TEXT["titles"], NUMBERS, strict=True):
        im = paper.copy()
        pen = ImageDraw.Draw(im)
        for text, size, y in ((f"Chapter {number}", 22, 28), (name, 28, 66)):
            font = ImageFont.truetype(path, size)
            while pen.textlength(text, font=font) > 226:
                size -= 1
                font = ImageFont.truetype(path, size)
            pen.text((136, y), text, font=font, anchor="mm", fill="white", stroke_width=2, stroke_fill="black")
        # 255 colours; index 0 stays the disc's 0x8000 (black), and the old picture's black margin keeps it.
        small = im.quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        colours = small.getpalette()[:765]
        colours += [0] * (765 - len(colours))
        pal = [0x8000] + [max(1, r * 31 // 255 | g * 31 // 255 << 5 | b * 31 // 255 << 10)
                          for r, g, b in zip(*[iter(colours)] * 3)]
        old_pal, old = parts(data)[0], pixels(data)
        rows = [[0 if old_pal[old[y][x]] == 0x8000 and max(paper.getpixel((x, y))) < 16
                 and max(im.getpixel((x, y))) < 16 else small.getpixel((x, y)) + 1
                 for x in range(im.width)] for y in range(im.height)]
        out.append(pack(data, rows, pal))
    return out


def narration(name, data):
    pal = parts(data)[0]
    blank = pal.index(0x8000) if 0x8000 in pal else pal.index(0)
    dark = min((i for i in range(16) if i != blank), key=lambda i: sum(tim._rgb(pal[i])))
    rows = [[blank] * 256 for _ in range(256)]
    for (top, _), text in zip(rects(name), TEXT["narration"][name]):
        for i, line in enumerate(paragraph(text[1])):
            draw(rows, (255 - latin.pixels(line)) // 2, top + i * ROW, line, pal.index(WHITE), dark)
    return pack(data, rows)


def paragraph(text):
    """The fewest rows that hold the text, then as even as they get."""
    lines = layout.wrap(text, 250)
    for limit in range(100, 250, 5):
        even = layout.wrap(text, limit)
        if len(even) == len(lines):
            return even
    return lines


def rects(name):
    """[(first pixel row, height)] of each paragraph in the picture, one empty row between them."""
    out, top = [], 0
    for _, text in TEXT["narration"][name]:
        rows = len(paragraph(text))
        out.append((top, rows * ROW))
        top += (rows + 1) * ROW if name != "NA2" else rows * ROW + 4
    if out[-1][0] + out[-1][1] > 256:
        raise ValueError(f"{name}: {out[-1][0] + out[-1][1]} rows of pixels, 256 fit")
    return out


def staff(name, data):
    """Credits pages. "0 text" at the left, "1 text" indented, "0 role|name" in two columns, "0@Y text" from row Y on,
    "cY text" centred at Y, "" a gap; "##" is the face drawn in NO02's name. The page is shown from y=40-60 of a
    240-line screen, so it ends at row LAST."""
    pal, old = parts(data)[0], pixels(data)
    blank, white = pal.index(0x8000), pal.index(WHITE)
    rows = [[blank] * 256 for _ in range(256)]
    y = 0
    for line in TEXT["staff"][name]:
        if not line:
            y += 5
            continue
        where, _, text = line.partition(" ")
        if where[0] == "c":
            draw(rows, (256 - latin.pixels(text)) // 2, int(where[1:]), text, white)
            continue
        where, _, at = where.partition("@")
        y = int(at or y)
        x = 40 if where == "1" else 6
        first, _, second = text.partition("|")
        right = max(x + latin.pixels(first), 90 + latin.pixels(second))
        if right > (218 if name == "NO02" else 256) or y > LAST - 12:
            raise ValueError(f"{name}: {text!r} doesn't fit (x {right}, y {y})")
        draw(rows, x, y, first.replace("##", "    "), white)
        draw(rows, 90, y, second, white)
        if "##" in first:
            left = x + latin.pixels(first.partition("##")[0]) + 1
            for j in range(FACE[1], FACE[3]):
                rows[y + j - FACE[1] - 1][left:left + FACE[2] - FACE[0]] = old[j][FACE[0]:FACE[2]]
        y += 13
    if name == "NO02":  # the moon and the paw print, drawn as sprites beside two of the names
        for j in range(240, 256):
            rows[j][224:] = old[j][224:]
    return pack(data, rows)


def show(disc, data):
    """An MSG script with the ISPRITE rectangle of each narration paragraph set to rects()."""
    lines = data.split(b"\r\n")
    todo, name = [], None
    for i, line in enumerate(lines):
        load = re.match(rb'LOAD "VISUAL\\NA\\(\w+)\.TIM"', line)
        if load:
            name = load[1].decode()
            todo = rects(name)
        elif todo and line.startswith(b"ISPRITE"):
            top, height = todo.pop(0)
            lines[i], n = re.subn(rb"-\( 25[56], \d+ \)-\( 0, +\d+ \)-\( 0, 0, 0 \)-\( 0, 0 \)",
                                  b"-( 255, %d )-( 0, %d )-( 0, 0, 0 )-( 0, 0 )" % (height, top), line)
            if n != 1:
                raise ValueError(f"{disc}:{i + 1}: not a narration sprite: {line!r}")
    if todo:
        raise ValueError(f"{disc}: {name} paragraphs never shown: {todo}")
    return b"\r\n".join(lines)


def files():
    build.unpack()
    tree = build.DISC / "tree"

    def read(path):
        return (tree / path).read_bytes()

    out = {"BATTLE/NAME.TIM": plates(read("BATTLE/NAME.TIM"))}
    cards = [f"VISUAL/TITLE/TITLE{n:02}.TIM" for n in range(1, 14)]
    out.update(zip(cards, titles([read(c) for c in cards])))
    for name in TEXT["narration"]:
        out[f"VISUAL/NA/{name}.TIM"] = narration(name, read(f"VISUAL/NA/{name}.TIM"))
    for name in TEXT["staff"]:
        out[f"VISUAL/STAFF/{name}.TIM"] = staff(name, read(f"VISUAL/STAFF/{name}.TIM"))
    return out


def previews():
    out = {}
    for path, data in files().items():
        png = io.BytesIO()
        tim.decode(data)[0].save(png, "PNG")
        out[path.replace("/", "_").replace(".TIM", ".png")] = png.getvalue()
    return out


def main():
    new = previews()
    if sys.argv[1:] == ["check"]:
        old = {p.name: Image.open(p).convert("RGB").tobytes() for p in OUT.glob("*.png")}
        bad = [n for n, png in new.items() if old.get(n) != Image.open(io.BytesIO(png)).convert("RGB").tobytes()]
        bad += sorted(set(old) - set(new))
        print(f"{len(new)} pictures, " + (f"not current in gfx/out: {bad}" if bad else "all current"))
        return 1 if bad else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, png in new.items():
        (OUT / name).write_bytes(png)
    print(f"{len(new)} pictures in {OUT.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
