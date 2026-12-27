"""The built disc, read back from the image itself and judged against the original disc and script/, not against what
the builder meant: exit 1 on any missing, wrong or extra write.

    python -X utf8 tools/discdiff.py [build/seirei_en.cue]

Unpacks the image with dumpsxiso. Same files, system area and CD audio; the files that hold text (by a fresh extraction
of the original) change and no other. MSG: the original's lines, byte for byte, with each entry's lines holding its
English and the narration sprites holding their new rectangle. EXE: the original's bytes with only the engine patch,
each entry's string in its slot or relocated with every pointer moved, and every changed byte in the build's write log.
TIM: the reviewed pictures in gfx/out/, byte for byte what tools/gfx.py makes, with the original's palettes except on
the chapter cards. No Japanese the game can reach (only the Japanese save title's place holds
full-width text: D11).
"""
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import extract
import gfx
import latin
import layout
import romdiff
import tim

VERIFY = build.DISC / "verify"
CARD_TITLE = "Ｐｒｉｎｃｅｓｓ　ｏｆ　Ｄａｒｋｎｅｓｓ"  # D11: the BIOS shows two-byte characters only
# Pictures the scripts show one narration paragraph at a time (docs/re/graphics.md): their sprite rectangles change.
NARRATION = {"MSG/PROLOGUE.MSG": ["NA1", "NA2"], "MSG/STAGE_13/STAGE13B.MSG": ["ENDING"]}
# The graphics survey (docs/re/graphics.md): every picture to redraw, and the one beside them already in English.
PICTURES = ["BATTLE/NAME.TIM", *(f"VISUAL/TITLE/TITLE{n:02}.TIM" for n in range(1, 14)),
            *(f"VISUAL/NA/{n}.TIM" for n in ("NA1", "NA2", "ENDING")),
            "VISUAL/STAFF/STAFF.TIM", *(f"VISUAL/STAFF/NO{n:02}.TIM" for n in range(9))]
KEPT = {"VISUAL/STAFF/SE.TIM"}  # SHOEISHA
PROGRAMS = ["SLPS_012.71", *(f"BIN/{n}.EXE" for n in ("CAMP", "MAIN", "OPENING", "TITLE", "VISUAL"))]
CODES = re.compile(r"\[(W[0-9K]|cls|~c\d{3})\]")
CONVERSIONS = re.compile(r"%-?\d*([a-z])")  # the type only: column widths differ in English


def words(text):
    return CODES.sub("", text.replace("[n]", " ").replace("[cls]", " ")).split()


def english_problems(e):
    """The entry's English as the game gets it: the Japanese's codes and conversions, the script's words."""
    final = layout.final(e)
    out = []
    if not e["en"].strip() or e["id"] != "CAMP-01400" and extract.is_japanese(e["en"]):
        out.append("no English")
    if CODES.findall(final) != CODES.findall(e["jp"]):
        out.append("control codes differ from the Japanese")
    if CONVERSIONS.findall(final) != CONVERSIONS.findall(e["jp"]):
        out.append("conversions differ from the Japanese")
    if words(final) != words(e["en"]):
        out.append("the laid out text lost or gained words")
    return out


def script_problems(fresh, entries):
    """The script's entries against a fresh extraction of the original, and each one's English."""
    keys = ("id", "jp", "line", "count", "off", "room")
    if [{k: e.get(k) for k in keys} for e in entries] != [{k: e.get(k) for k in keys} for e in fresh]:
        return ["script/ doesn't hold the original's entries (tools/extract.py check)"]
    return [f"{e['id']}: {p}" for e in entries for p in english_problems(e)]


def msg_decode(line):
    """A built dialogue line as written in script/: high-bit ASCII and the plain W and cls codes. None if it holds
    anything else."""
    out, at = "", 0
    while at < len(line):
        if line[at] >= 0x80 and chr(line[at] & 0x7F) in latin.WIDTH:
            out += chr(line[at] & 0x7F)
            at += 1
        elif code := re.compile(rb"W[0-9K]|cls").match(line, at):
            out += f"[{code[0].decode()}]"
            at = code.end()
        else:
            return None
    return out


def sprite_lines(disc, data):
    """{original line index: the line wanted} for the sprites that show this script's narration paragraphs."""
    out, shown, queue = {}, [], []
    for i, line in enumerate(data.split(b"\r\n")):
        if load := re.match(rb'LOAD "VISUAL\\NA\\(\w+)\.TIM"', line):
            shown.append(load[1].decode())
            queue = list(gfx.rects(shown[-1]))
        elif queue and line.startswith(b"ISPRITE"):
            top, height = queue.pop(0)
            m = re.fullmatch(rb"(ISPRITE .*?)-\( 25[56], \d+ \)-\( 0, +\d+ \)(-\( 0, 0, 0 \)-\( 0, 0 \).*)", line)
            if not m:
                raise ValueError(f"{disc}:{i + 1}: not a narration sprite: {line!r}")
            out[i] = m[1] + b"-( 255, %d )-( 0, %d )" % (height, top) + m[2]
    if shown != NARRATION.get(disc, []) or queue:
        raise ValueError(f"{disc}: narration {shown}, {len(queue)} paragraphs without a sprite")
    return out


def msg_problems(old, new, entries, sprites):
    """Walk both command streams: only an entry's lines and the narration sprites may differ."""
    a, b = old.split(b"\r\n"), new.split(b"\r\n")
    spans = {e["line"]: e for e in entries}
    out, i, j = [], 0, 0
    while i < len(a):
        if e := spans.get(i):
            want = layout.final(e)
            count = want.count("[n]") + 1
            got = [msg_decode(line) for line in b[j:j + count]]
            if None in got or "[n]".join(got) != want:
                return out + [f"{e['id']}: built line {j + 1} isn't its English: {b[j:j + count]}"]
            i, j = i + e["count"], j + count
            continue
        want = sprites.get(i, a[i])
        if j >= len(b) or b[j] != want:
            return out + [f"original line {i + 1} {want!r}, built line {j + 1} {b[j:j + 1]}"]
        i, j = i + 1, j + 1
    if j != len(b):
        out.append(f"{len(b) - j} lines added at the end")
    return out


def msg_japanese(data):
    """The game's own scan of a built script, apart from the entries: every line up to `end` with a high byte is
    wholly the high-bit English alphabet."""
    bad = []
    for n, line in enumerate(data.split(b"\r\n"), 1):
        if re.match(rb"end\b", line):
            break
        if any(c >= 0x80 for c in line) and msg_decode(line) is None:
            bad.append((n, line))
    if not bad:
        return []
    return [f"Japanese or unknown bytes on {len(bad)} lines, first line {bad[0][0]}: {bad[0][1]!r}"]


def exe_problems(old, new, entries, asm, free_end):
    """asm: {offset: byte} of the engine patch; relocated strings lie between it and free_end. Every entry's English is
    where the original's references now lead, and nothing else differs."""
    if len(old) != len(new):
        return [f"size {len(new)}, was {len(old)}"]
    out, allowed, taken = [], set(asm), set()
    if wrong := [i for i, b in asm.items() if new[i] != b]:
        out.append(f"the engine patch isn't what tools/latin.asm makes, at {[hex(i) for i in sorted(wrong)[:8]]}")
    # Relocated strings go after the patch, inside the conversion code it replaced.
    refs = extract.references(old)
    for e in entries:
        off, room = e["off"], e["room"]
        raw = extract.exe_encode(e["en"]) + b"\0"
        pointers = refs.get(off, [])
        allowed.update(range(off, off + room))
        if len(raw) <= room:
            if new[off:off + room] != raw.ljust(room, b"\0"):
                out.append(f"{e['id']}: its slot doesn't hold its English")
            continue
        if new[off:off + room] != bytes(room):
            out.append(f"{e['id']}: relocated, but the old slot isn't cleared")
        if not pointers or any(struct.unpack_from("<I", old, p)[0] != latin.BASE + off for p in pointers):
            out.append(f"{e['id']}: relocated, but not every reference is a pointer word")
            continue
        if any(off < r < off + room for r in refs):
            out.append(f"{e['id']}: relocated, but something points inside the old slot")
        targets = {struct.unpack_from("<I", new, p)[0] - latin.BASE for p in pointers}
        at = min(targets)
        space = set(range(at, at + len(raw)))
        if len(targets) != 1 or new[at:at + len(raw)] != raw:
            out.append(f"{e['id']}: its pointers don't all lead to its English: {[hex(t) for t in sorted(targets)]}")
            continue
        if not max(asm, default=len(new)) < at or at + len(raw) > free_end or space & taken:
            out.append(f"{e['id']}: relocated to {at:#x}, outside the free space or over another string")
        taken |= space
        allowed |= space
        for p in pointers:
            allowed.update(range(p, p + 4))
    if bad := [i for i, (x, y) in enumerate(zip(old, new)) if x != y and i not in allowed]:
        out.append(f"{len(bad)} bytes outside the allowed places, first at {[hex(i) for i in bad[:8]]}")
    return out


def free_end(name):
    lookup, _ = latin.HOOKS[name]
    return lookup - latin.BASE + 0x708


def reachable_japanese(name, data):
    """Japanese in any string a pointer word or lui pair of the built EXE leads to."""
    ranges = [*extract.RANGES[name], (latin.HOOKS[name][0] - latin.BASE, free_end(name))]
    for target in sorted(extract.references(data)):
        if any(a <= target < b for a, b in ranges):
            text = data[target:data.find(b"\0", target)].decode("cp932", "ignore")
            # Control bytes: a table, not a string (extract.exe_entries reads it the same way).
            if extract.is_japanese(text) and text != CARD_TITLE and not any(c < " " and c != "\n" for c in text):
                yield f"a pointer leads to Japanese at {target:#x}: {text!r}"


def branches_into(data, spans):
    """Branches and jumps of the original, from within 4 KB, that land inside code the patch replaces."""
    out = []
    for a, b in spans:
        for at in range(max(0x800, a - 4096) & ~3, min(len(data) - 3, b + 4096), 4):
            if a <= at < b:
                continue
            word = struct.unpack_from("<I", data, at)[0]
            op, target = word >> 26, None
            if op in (2, 3):  # j, jal
                pc = latin.BASE + at + 4
                target = ((pc & 0xF0000000) | (word & 0x3FFFFFF) << 2) - latin.BASE
            elif op in (1, 4, 5, 6, 7):  # the conditional branches
                low = word & 0xFFFF
                target = at + 4 + ((low - ((low & 0x8000) << 1)) << 2)
            if target is not None and a < target < b:
                out.append(f"the branch at {at:#x} lands at {target:#x}, inside the patched code {a:#x}-{b:#x}")
    return out


def log_problems(old, new, log):
    """romdiff.py --writes: the log's original and new bytes hold, no write overlaps, no change is unlogged."""
    if not log.is_file():
        return [f"no write log {log.name} (tools/build.py)"]
    return romdiff.check(old, new, set(), romdiff.load_writes(log))[0]


def tim_shape(data):
    """(size, flags and each block's length and rectangle) of a TIM."""
    flags = struct.unpack_from("<I", data, 4)[0]
    at, blocks = 8, []
    for _ in range(2 if flags & 8 else 1):
        blocks.append(data[at:at + 12])
        at += struct.unpack_from("<I", data, at)[0]
    return len(data), flags, blocks


def tim_problems(name, old, new, made):
    """made: tools/gfx.py's bytes for this picture. The preview shows palette 0's colours only, so the other palettes,
    the sprites they draw and pixel values of one colour (transparent or black) need the bytes themselves."""
    if tim_shape(old) != tim_shape(new):
        return ["TIM size or block headers changed"]
    out = []
    # Only the chapter cards are redrawn with colours of their own.
    if not name.startswith("VISUAL/TITLE/") and gfx.parts(old)[0] != gfx.parts(new)[0]:
        out.append("palettes changed")
    if name == "VISUAL/STAFF/NO02.TIM":  # the moon and the paw print, shown with the other two palettes
        a, b = gfx.pixels(old), gfx.pixels(new)
        if any(a[y][224:256] != b[y][224:256] for y in range(240, 256)):
            out.append("the sprites at (224,240) and (240,240) changed")
    if new != made:
        out.append("isn't the picture tools/gfx.py makes")
    png = gfx.OUT / name.replace("/", "_").replace(".TIM", ".png")
    with Image.open(png) as want:
        if tim.decode(new)[0].convert("RGB").tobytes() != want.convert("RGB").tobytes():
            out.append(f"doesn't show gfx/out/{png.name}")
    return out


def program_japanese(tree, title_slot):
    """The skill's Shift-JIS scan over each program by itself (references/pipeline.md, leftover Japanese)."""
    from skill import SCRIPTS  # here: a clone without the skill can still run the tests

    known = VERIFY / "known.txt"
    known.write_text("".join(f"{i:X} D11 save title\n" for i in title_slot), encoding="utf-8")
    for name in PROGRAMS:
        cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "jp_left.py"), str(tree / name), "--sjis"]
        if name == "BIN/CAMP.EXE":
            cmd += ["--known", str(known)]
        run = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if run.returncode:
            yield f"{name}: jp_left.py: {(run.stdout + run.stderr).strip()[-600:]}"


def unpack(cue):
    shutil.rmtree(VERIFY, ignore_errors=True)
    rel = VERIFY.relative_to(ROOT).as_posix()
    build.tool("dumpsxiso", "-x", f"{rel}/tree", "-s", f"{rel}/layout.xml", cue.relative_to(ROOT).as_posix())
    return VERIFY / "tree"


def files(tree):
    return {p.relative_to(tree).as_posix(): p for p in tree.rglob("*") if p.is_file()}


def compare(cue):
    """(files changed, files, entries checked, problems)"""
    build.unpack()
    tree = unpack(cue)
    old, new = files(build.DISC / "tree"), files(tree)
    problems = [f"{n}: only on one disc" for n in sorted(old.keys() ^ new.keys())]
    sources = {disc: (path, data) for path, disc, data in extract.sources()}
    survey = {p.relative_to(build.DISC / "tree").as_posix() for k in ("BATTLE/NAME.TIM", "VISUAL/TITLE/*.TIM",
              "VISUAL/NA/*.TIM", "VISUAL/STAFF/*.TIM") for p in (build.DISC / "tree").glob(k)}
    if survey != set(PICTURES) | KEPT:
        problems.append(f"pictures outside the survey: {sorted(survey ^ (set(PICTURES) | KEPT))}")
    want = set(PICTURES)
    pictures = gfx.files()
    changed = checked = 0
    title_slot = range(0)
    for name in sorted(old.keys() & new.keys()):
        a, b = old[name].read_bytes(), new[name].read_bytes()
        found = []
        if name in sources:
            fresh = extract.extract(name, a)
            entries = extract.load(sources[name][0])
            if fresh or name in NARRATION:
                want.add(name)
            found = script_problems(fresh, entries)
            checked += len(fresh)
            if not found and name.endswith(".MSG"):
                found = msg_problems(a, b, entries, sprite_lines(name, a)) + msg_japanese(b)
            elif not found:
                stem = Path(name).stem
                final = [{**e, "en": layout.final(e)} for e in entries]
                found = exe_problems(a, b, final, latin.asm_writes(stem, len(a)), free_end(stem))
                found += branches_into(a, latin.hook_spans(stem, len(a)))
                found += log_problems(a, b, build.WRITES / f"{stem}.txt")
                found += list(reachable_japanese(stem, b))
        if name == "BIN/CAMP.EXE":
            # The one full-width text left: its slot is excluded from the scans only while it holds D11's title.
            at, want_title = 0x1400, extract.exe_encode(CARD_TITLE).ljust(44, b"\0")
            if b[at:at + len(want_title)] == want_title:
                title_slot = range(at, at + len(want_title))
            else:
                found.append(f"the save title at {at:#x} isn't D11's {CARD_TITLE}")
        if name in PICTURES:
            found = tim_problems(name, a, b, pictures[name])
        changed += a != b
        if a != b and name not in want:
            found.append("changed, but holds no text")
        if a == b and name in want:
            found.append("not changed: its text is still Japanese")
        problems += [f"{name}: {p}" for p in found]
    problems += [f"{name}: not on the disc" for name in sorted(want - new.keys())]
    problems += program_japanese(tree, title_slot)
    # The system area (license, boot logo) and the CD audio are outside the file tree.
    with open(build.TRACKS[0], "rb") as x, open(cue.with_suffix(".bin"), "rb") as y:
        if x.read(16 * build.SECTOR) != y.read(16 * build.SECTOR):
            problems.append("system area changed")
    audio = build.TRACKS[1].read_bytes()
    with open(cue.with_suffix(".bin"), "rb") as y:
        y.seek(-len(audio), 2)
        if y.read() != audio:
            problems.append("CD audio changed")
    return changed, len(old), checked, problems


def main(argv):
    cue = (ROOT / argv[0]) if argv else build.OUT.with_suffix(".cue")
    changed, total, checked, problems = compare(cue)
    for p in problems:
        print(p)
    print(f"discdiff: {checked} entries, {changed} of {total} files changed, {len(problems)} problems")
    if not problems:
        shutil.rmtree(VERIFY, ignore_errors=True)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
