"""Font metrics, English MSG encoding, and in-place patches to the three overlays."""
import re
import struct
import subprocess
import tempfile
from pathlib import Path

import build
import extract

ROOT = build.ROOT
BASE = 0x8001F800
# RAM addresses of Krom lookup and menu draw.
HOOKS = {"VISUAL": (0x8003D298, 0), "CAMP": (0x8002C444, 0x8002412C), "MAIN": (0x800384D8, 0x8002B4A4)}
CONTROL = re.compile(r"\[(W[0-9K]|cls|n)\]")


def font_data():
    out = bytearray()
    for line in (ROOT / "tbl/latin.txt").read_text("ascii").splitlines():
        if line.startswith("##"):
            continue
        char, data = line.split()
        char = " " if char == "space" else char
        rows = bytes.fromhex(data)
        if ord(char) != 32 + len(out) // 12 or len(rows) > 11 or (char != " " and not any(rows)):
            raise ValueError(line)
        width = max(rows).bit_length()
        out.append(width + 2 if width else 4)
        out.extend(row << (8 - width) for row in rows.ljust(11, b"\0"))
    if len(out) != 95 * 12:
        raise ValueError("incomplete ASCII font")
    return bytes(out)


FONT = font_data()
WIDTH = {chr(32 + i): advance for i, advance in enumerate(FONT[::12])}


def pixels(text):
    return sum(WIDTH[ch] for ch in text)


def literal(text):
    if any(ch not in WIDTH for ch in text):
        raise ValueError(f"outside printable ASCII: {text!r}")
    return bytes(ord(ch) | 128 for ch in text)


def encode(text):
    return b"".join((b"\r\n" if part == "n" else part.encode("ascii")) if i % 2 else literal(part)
                    for i, part in enumerate(CONTROL.split(text)))


def script(data, entries):
    lines = data.split(b"\r\n")
    for e in reversed(entries):
        raw = encode(e["en"])
        if any(len(re.sub(rb"W[0-9K]|cls", b"", ln)) > 62 for ln in raw.split(b"\r\n")):
            raise ValueError(f"{e['id']}: over 62 bytes on one line")
        lines[e["line"]:e["line"] + e["count"]] = [raw]
    out = b"\r\n".join(lines)
    if len(out) > 0xa000:
        raise ValueError(f"{entries[0]['id']}: MSG exceeds 20 sectors")
    return out


def overlay(name, data, entries):
    lookup, draw = HOOKS[name]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "game.exe"
        path.write_bytes(data)
        (path.parent / "latin.bin").write_bytes(FONT)
        cmd = [ROOT / "tools/armips/armips.exe", ROOT / "tools/latin.asm", "-erroronwarning",
               "-strequ", "overlay", path.name]
        for key, val in (("visual", int(not draw)), ("lookup", lookup), ("draw", draw)):
            cmd.extend(["-definelabel", key, hex(val)])
        subprocess.run(cmd, cwd=tmp, check=True)
        out = bytearray(path.read_bytes())
    if len(out) != len(data) or out.count(FONT) != 1:
        raise ValueError(f"{name}: font patch failed")
    # The end of the old conversion code is available for strings referenced
    # exclusively by pointer words (including names in tiny katakana slots).
    pos = out.index(FONT) + len(FONT)
    end = lookup - BASE + 0x708
    refs = extract.references(data)
    for e in entries:
        off, size = e["off"], e["room"]
        raw = extract.exe_encode(e["en"]) + b"\0"
        if len(raw) > size:
            pointers = refs.get(off, [])
            if not draw or not pointers or pos + len(raw) > end or any(
                    struct.unpack_from("<I", data, p)[0] != BASE + off for p in pointers):
                raise ValueError(f"{e['id']}: {len(raw)} bytes in {size}, cannot relocate")
            for p in pointers:
                struct.pack_into("<I", out, p, BASE + pos)
            out[off:off + size] = bytes(size)
            off, size = pos, len(raw)
            pos += size
        out[off:off + size] = raw.ljust(size, b"\0")
    return bytes(out)
