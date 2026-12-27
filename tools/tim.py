"""PS1 TIM pictures: decode to PNG and draw contact sheets for the graphics-text survey.

    python -X utf8 tools/tim.py sheets [--tree work/disc/tree] [--out work/gfx/sheets]

One sheet per 9 distinct pictures (identical files listed once), labelled with path, size and palette count;
index.tsv maps each picture to its sheet. Pictures are drawn with palette 0: a sprite whose words only show in
another palette looks blank or wrong here, so re-render it with --clut N (decode()).
"""
import argparse
import hashlib
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent


def _rgb(v):
    return ((v & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v >> 10 & 31) * 255 // 31)


def decode(data, clut=0):
    """(image, info). Raises ValueError when the bytes are not a TIM this can draw."""
    if len(data) < 20 or struct.unpack_from("<I", data)[0] != 0x10:
        raise ValueError("not a TIM")
    flags = struct.unpack_from("<I", data, 4)[0]
    mode, has_clut = flags & 7, flags & 8
    off = 8
    pals = []
    if has_clut:
        size, _, _, w, h = struct.unpack_from("<IHHHH", data, off)
        per = 16 if mode == 0 else 256
        colors = struct.unpack_from(f"<{w * h}H", data, off + 12)
        pals = [colors[i:i + per] for i in range(0, len(colors), per)]
        off += size
    _, x, y, w, h = struct.unpack_from("<IHHHH", data, off)
    px = data[off + 12:off + 12 + w * 2 * h]
    px += b"\0" * (w * 2 * h - len(px))
    if mode in (0, 1):
        pal = pals[clut % len(pals)] if pals else [i * 2114 for i in range(16 if mode == 0 else 256)]
        if mode == 0:
            width = w * 4
            idx = bytes(n for b in px for n in (b & 15, b >> 4))
        else:
            width = w * 2
            idx = px
        img = Image.frombytes("P", (width, h), idx)
        table = []
        for i in range(256):
            table += _rgb(pal[i]) if i < len(pal) else (255, 0, 255)
        img.putpalette(table)
        img = img.convert("RGB")
    elif mode == 2:
        width = w
        img = Image.new("RGB", (w, h))
        img.putdata([_rgb(v) for v in struct.unpack(f"<{w * h}H", px)])
    else:
        raise ValueError(f"TIM mode {mode}")
    return img, {"bpp": (4, 8, 16)[mode], "w": width, "h": h, "cluts": len(pals), "vram": (x, y)}


def sheets(tree, out, per=9, cell=(400, 300)):
    out.mkdir(parents=True, exist_ok=True)
    seen, items, index = {}, [], []
    for path in sorted(tree.rglob("*.TIM")):
        data = path.read_bytes()
        name = path.relative_to(tree).as_posix()
        digest = hashlib.sha1(data).hexdigest()
        if digest in seen:
            index.append((name, f"same as {seen[digest]}"))
            continue
        seen[digest] = name
        img, info = decode(data)
        if not img.width or not img.height:
            index.append((name, "empty"))
            continue
        items.append((name, img, info))
    for n in range(0, len(items), per):
        sheet = Image.new("RGB", (cell[0] * 3, (cell[1] + 16) * 3), (255, 0, 255))
        draw = ImageDraw.Draw(sheet)
        for i, (name, img, info) in enumerate(items[n:n + per]):
            cx, cy = i % 3 * cell[0], i // 3 * (cell[1] + 16)
            scale = min(cell[0] / img.width, cell[1] / img.height, 2)
            size = (max(1, int(img.width * scale)), max(1, int(img.height * scale)))
            sheet.paste(img.resize(size, Image.NEAREST), (cx, cy + 16))
            draw.rectangle((cx, cy, cx + cell[0] - 1, cy + 15), fill=(255, 255, 255))
            draw.text((cx + 2, cy + 2), f"{name} {info['w']}x{info['h']} {info['bpp']}bpp p{info['cluts']}",
                      fill=(0, 0, 0))
            index.append((name, f"sheet{n // per:02d}.png"))
        sheet.save(out / f"sheet{n // per:02d}.png")
    (out / "index.tsv").write_text("".join(f"{a}\t{b}\n" for a, b in index), encoding="utf-8")
    print(f"{len(items)} distinct pictures, {(len(items) + per - 1) // per} sheets in {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sheets"])
    ap.add_argument("--tree", type=Path, default=ROOT / "work/disc/tree")
    ap.add_argument("--out", type=Path, default=ROOT / "work/gfx/sheets")
    args = ap.parse_args()
    sheets(args.tree, args.out)


if __name__ == "__main__":
    main()
