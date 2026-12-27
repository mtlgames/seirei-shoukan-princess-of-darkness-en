"""Font metrics, English MSG encoding, and in-place patches to the three overlays."""
import functools
import hashlib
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
# SHA-1 of the dump's bytes under hook_spans(): the build stops if the patch would land on anything else.
HOOK_SHA1 = {"VISUAL": "da0a67ac7e991cd42800135753a139f6cd224f48", "CAMP": "14743ddcefaec9c0ec4d66b66b3da4ba13b7e099",
             "MAIN": "c8fc2199aec8d978d40ab5727ab9e57e8f6bd711"}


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


def assemble(name, data):
    """data with tools/latin.asm applied."""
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
        return path.read_bytes()


@functools.lru_cache(maxsize=None)
def asm_writes(name, size):
    """{file offset: byte} tools/latin.asm writes in this overlay: assembled onto all-00 and all-FF images."""
    low, high = assemble(name, bytes(size)), assemble(name, b"\xff" * size)
    return {i: a for i, (a, b) in enumerate(zip(low, high)) if a != 0 or b != 0xff}


def spans(offsets):
    """[(start, end)] of the runs in a set of offsets."""
    out = []
    for i in sorted(offsets):
        if out and out[-1][1] == i:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return [tuple(s) for s in out]


def hook_spans(name, size):
    """Original code the patch replaces: what it writes, and the whole of each function it rewrites (the .area
    blocks of tools/latin.asm)."""
    lookup, draw = HOOKS[name]
    covered = set(asm_writes(name, size))
    for start, length in [(lookup, 0x708), (draw + 0x378, 0x108) if draw else (0x80030044, 0xb4)]:
        covered.update(range(start - BASE, start - BASE + length))
    return spans(covered)


def hook_digest(name, data):
    return hashlib.sha1(b"".join(data[a:b] for a, b in hook_spans(name, len(data)))).hexdigest()


def overlay(name, data, entries, writes=None):
    """The patched EXE. writes: a list that gets every write as (offset, original bytes, new bytes, owner)."""
    lookup, draw = HOOKS[name]
    if hook_digest(name, data) != HOOK_SHA1[name]:
        raise ValueError(f"{name}: the code under the patch isn't the original's")
    patched = assemble(name, data)
    if len(patched) != len(data) or patched.count(FONT) != 1:
        raise ValueError(f"{name}: font patch failed")
    out = bytearray(data)

    def put(off, raw, by):
        if writes is not None:
            writes.append((off, data[off:off + len(raw)], bytes(raw), by))
        out[off:off + len(raw)] = raw

    for a, b in spans(asm_writes(name, len(data))):
        put(a, patched[a:b], "latin.asm")
    if out != patched:
        raise ValueError(f"{name}: the patch writes outside its own spans")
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
                put(p, struct.pack("<I", BASE + pos), f"{e['id']} pointer")
            put(off, bytes(size), f"{e['id']} old slot")
            off, size = pos, len(raw)
            pos += size
        put(off, raw.ljust(size, b"\0"), e["id"])
    return bytes(out)
