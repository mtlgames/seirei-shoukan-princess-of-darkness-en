"""The script text: script/msg/<SCRIPT>.json (MSG dialogue) and script/exe/<EXE>.json (strings inside the EXEs).

    python -X utf8 tools/extract.py dump    write script/ from the disc (keeps the English already there)
    python -X utf8 tools/extract.py check   phase 4: script/ matches the disc, rebuilding it from the Japanese gives
                                            the original bytes, and no Japanese text is left outside an entry

Entry text is the game's bytes as cp932, with control codes in brackets: [W6] [WK] [cls] (MSG), [~c832] (EXE colour),
[n] (a new line: the next script line in a MSG file, byte 0x0A in an EXE). Formats: docs/re/text.md.
"""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build

SCRIPT = ROOT / "script"
# File-offset ranges of each EXE that hold its strings (docs/re/text.md). check() looks for text outside them.
RANGES = {"CAMP": [(0x900, 0x1530), (0x22660, 0x226B0)],
          "MAIN": [(0xE80, 0x1900), (0x56B00, 0x56D04)],
          "VISUAL": [(0xA00, 0x3A40)]}
TALK = (0xA74, 0x35F4)  # VISUAL.EXE after-battle talk: fixed records reached by index, so most have no reference
HEADERS = {("CAMP", 0x1400): "memory card save title: full-width only, at most 64 bytes"}
# Bytes outside RANGES that decode as kana but are code, not text.
NOT_TEXT = {("VISUAL", 0x13B3E)}

MSG_CODE = re.compile(r"W[0-9K]|cls")
EXE_CODE = re.compile(r"~c\d{3}")
# A byte pair that reads as a kana or full-width character, and a half-width katakana run.
PAIRS = re.compile(rb"(?:\x82[\x4f-\xf1]|\x83[\x40-\x96]|\x81[\x40-\x9f]){3,}")


def is_japanese(text):
    return any("　" <= c <= "ヿ" or "一" <= c <= "鿿" or "＀" <= c <= "ﾟ" for c in text)


def msg_decode(line):
    text = line.decode("cp932")
    if rest := [c for c in MSG_CODE.sub("", text) if c < "\x80"]:
        raise ValueError(f"unknown code {rest} in {text!r}")
    return MSG_CODE.sub(lambda m: f"[{m[0]}]", text)


def msg_encode(text):
    """The script lines of one entry, without CRLF."""
    return [re.sub(r"\[(W[0-9K]|cls)\]", r"\1", part).encode("cp932") for part in text.split("[n]")]


def exe_decode(data):
    return EXE_CODE.sub(lambda m: f"[{m[0]}]", data.decode("cp932")).replace("\n", "[n]")


def exe_encode(text):
    return re.sub(r"\[(~c\d{3})\]", r"\1", text.replace("[n]", "\n")).encode("cp932")


def text_lines(lines):
    """Indexes of the lines the game shows: the ones with Japanese in them, up to `end` (the rest is comment)."""
    for i, line in enumerate(lines):
        if re.match(rb"end\b", line):
            return
        if any(b >= 0x80 for b in line):
            if line[0] < 0x80 and not re.match(rb"(W[0-9K])+", line):
                raise ValueError(f"Japanese inside a command, line {i}: {line!r}")
            yield i


def msg_entries(name, data):
    """One entry per message: consecutive text lines, cut after a line that waits for a button (WK)."""
    lines = data.split(b"\r\n")
    groups = []
    for i in text_lines(lines):
        if groups and groups[-1][-1] == i - 1 and not re.search(rb"WK(cls)?$", lines[i - 1].rstrip()):
            groups[-1].append(i)
        else:
            groups.append([i])
    return [{"id": f"{name}-{n:03d}", "jp": "[n]".join(msg_decode(lines[i]) for i in group), "en": "",
             "line": group[0], "count": len(group)} for n, group in enumerate(groups, 1)]


def references(data):
    """{file offset: [offsets of the words or instructions that build its address]}: pointer words and
    lui + addiu/ori/load/store pairs. What relocating a string has to update."""
    load = struct.unpack_from("<I", data, 0x18)[0]
    words = struct.unpack_from(f"<{(len(data) - 0x800) // 4}I", data, 0x800)
    found, high = {}, {}

    def add(address, at):
        if load <= address < load + len(data) - 0x800:
            found.setdefault(address - load + 0x800, []).append(at)

    for i, word in enumerate(words):
        at = 0x800 + i * 4
        add(word, at)
        op, rs, rt, low = word >> 26, (word >> 21) & 31, (word >> 16) & 31, word & 0xFFFF
        if op == 0x0F:  # lui
            high[rt] = (low << 16, i)
        elif op in (0x09, 0x0D, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B) and rs in high and i - high[rs][1] <= 16:
            add(high[rs][0] | low if op == 0x0D else high[rs][0] + low - ((low & 0x8000) << 1), at)
    return found


def exe_starts(exe, data):
    starts = set(references(data))
    starts.update(m.start() + TALK[0] for m in re.finditer(rb"[^\0]+", data[slice(*TALK)]) if exe == "VISUAL")
    return sorted(s for s in starts if any(a <= s < b for a, b in RANGES[exe]))


def exe_entries(exe, data):
    entries = []
    for off in exe_starts(exe, data):
        raw = data[off:data.index(b"\0", off)]
        try:
            text = raw.decode("cp932")
        except UnicodeDecodeError:
            continue
        if not is_japanese(text) or any(c < " " and c != "\n" for c in text):
            continue
        end = off + len(raw)
        while data[end] == 0:
            end += 1
        entry = {"id": f"{exe}-{off:05x}", "jp": exe_decode(raw), "en": "", "off": off, "room": end - off}
        if (exe, off) in HEADERS:
            entry["notes"] = HEADERS[exe, off]
        entries.append(entry)
    return entries


def sources():
    """[(script file, disc path, original bytes)] of every file that holds text."""
    build.unpack()
    tree = build.DISC / "tree"
    paths = sorted(tree.glob("MSG/**/*.MSG")) + [tree / f"BIN/{exe}.EXE" for exe in RANGES]
    return [(SCRIPT / ("msg" if p.suffix == ".MSG" else "exe") / f"{p.stem}.json", p.relative_to(tree).as_posix(),
             p.read_bytes()) for p in paths]


def extract(disc_path, data):
    name = Path(disc_path).stem
    return msg_entries(name, data) if disc_path.endswith(".MSG") else exe_entries(name, data)


def rebuild(disc_path, data, entries, field="jp"):
    """The file with every entry's `field` text put back. EXE strings stay in place (relocation is the build's job)."""
    if disc_path.endswith(".MSG"):
        lines = data.split(b"\r\n")
        for e in sorted(entries, key=lambda e: e["line"], reverse=True):
            lines[e["line"]:e["line"] + e["count"]] = msg_encode(e[field])
        return b"\r\n".join(lines)
    out = bytearray(data)
    for e in entries:
        raw = exe_encode(e[field])
        if len(raw) >= e["room"]:
            raise ValueError(f"{e['id']}: {len(raw)} bytes in a slot of {e['room']}")
        out[e["off"]:e["off"] + e["room"]] = raw.ljust(e["room"], b"\0")
    return bytes(out)


def uncovered(disc_path, data, entries):
    """Japanese in the file that no entry holds."""
    if disc_path.endswith(".MSG"):
        lines = data.split(b"\r\n")
        held = {i for e in entries for i in range(e["line"], e["line"] + e["count"])}
        return [f"line {i}: {lines[i]!r}" for i in text_lines(lines) if i not in held]
    exe = Path(disc_path).stem
    held = set()
    for e in entries:
        held.update(range(e["off"], e["off"] + e["room"]))
    out = [f"{m.start():#x}: {m[0].decode('cp932', 'replace')}" for m in PAIRS.finditer(data)
           if m.start() not in held and (exe, m.start()) not in NOT_TEXT
           and sum("ぁ" <= c <= "ヶ" for c in m[0].decode("cp932", "replace")) >= 2]
    # Inside the string ranges, anything Japanese counts: single kanji, half-width names.
    for a, b in RANGES[exe]:
        for m in re.finditer(rb"[^\0]+", data[a:b]):
            tail = re.search(rb"(?:(?:[\x81-\x83\x88-\x9f\xe0-\xea][\x40-\xfc])|[\xa6-\xdf]){2,}$", m[0])
            if tail and a + m.end() - 1 not in held:
                out.append(f"{a + m.start():#x}: {tail[0].decode('cp932', 'replace')}")
    return out


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def dump():
    total, first = 0, {}
    for path, disc_path, data in sources():
        entries = extract(disc_path, data)
        if disc_path.endswith(".EXE"):  # the same string in two places (item names) goes to one translator batch
            for e in entries:
                e["dup"] = first.setdefault(e["jp"], e["id"])
        old ={e["id"]: e for e in load(path)}
        for e in entries:
            if e["id"] in old and old[e["id"]]["en"]:
                if old[e["id"]]["jp"] != e["jp"]:
                    sys.exit(f"{e['id']}: its Japanese changed under existing English; move that by hand first")
                e["en"] = old[e["id"]]["en"]
            if speaker := old.get(e["id"], {}).get("speaker"):  # set by hand: the disc doesn't name who talks
                e["speaker"] = speaker
        if lost := [i for i, e in old.items() if e["en"] and i not in {n["id"] for n in entries}]:
            sys.exit(f"{path.name}: would drop the English of {lost}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        total += len(entries)
    print(f"{total} entries in script/")


def problems():
    out = []
    for path, disc_path, data in sources():
        entries = load(path)
        fresh = extract(disc_path, data)
        keys = [k for k in ("id", "jp", "line", "count", "off", "room")]
        if [{k: e.get(k) for k in keys} for e in entries] != [{k: e.get(k) for k in keys} for e in fresh]:
            out.append(f"{path.relative_to(ROOT).as_posix()}: differs from the disc (tools/extract.py dump)")
            continue
        if rebuild(disc_path, data, entries) != data:
            out.append(f"{disc_path}: rebuilding from the Japanese changes bytes")
        out += [f"{disc_path} {gap}" for gap in uncovered(disc_path, data, entries)]
    # The other programs and the voice lists have no text; this fails if that stops being true.
    tree = build.DISC / "tree"
    for p in [tree / "SLPS_012.71", tree / "BIN/TITLE.EXE", tree / "BIN/OPENING.EXE", *sorted(tree.glob("REFER/**/*.TXT"))]:
        out += [f"{p.name} {m.start():#x}: {m[0].decode('cp932', 'replace')}" for m in PAIRS.finditer(p.read_bytes())
                if sum("ぁ" <= c <= "ヶ" for c in m[0].decode("cp932", "replace")) >= 2]
    return out


def main():
    if sys.argv[1:] == ["dump"]:
        dump()
        return 0
    if sys.argv[1:] == ["check"]:
        out = problems()
        for p in out[:40]:
            print(p)
        print("extract check: " + (f"FAILED ({len(out)})" if out else "ok"))
        return 1 if out else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
