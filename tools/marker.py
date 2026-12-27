"""Build and measure a disc with a unique printable key on every string."""
import argparse
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import build
import extract
import latin

WORK = build.ROOT / "work/marker"
OUT = build.OUT.with_name("marker.bin")
FORMAT = re.compile(r"%-?\d*[ds]|\[~c\d{3}\]")
SHOTS = build.ROOT / "work/qa/shots/marker"
ASCII = "".join(latin.WIDTH)
TORTURE = (ASCII[:34] + "  ", ASCII[34:63], ASCII[63:])
TOUR = {
    "smoke": [], "ascii": [2000], "element_prim": [2000], "intro_1": [2160],
    "measure_choice": [1800, 2400], "camp_items": [1200, 1350, 1800],
    "camp_equip": [1800], "measure_start": [1950], "measure_slot": [1800],
    "measure_item": [2100], "measure_cost": [2100], "measure_reward": [1800],
    "measure_notice": [1800], "battle_endturn": [1200, 1800],
    "battle_clear": [2000], "battle_levelup": [2500],
}


def group(e):
    if "line" in e:
        return "story"
    off = e["off"]
    if e["id"].startswith("VISUAL"):
        if off < 0xd74:
            return "choice"
        if off < 0x39f8 or off == 0x3a24:
            return "reply"
        return "question"
    if e["id"].startswith("CAMP"):
        if off < 0xc0c:
            return "camp-item" if off < 0xad0 else "camp-equip"
        if off >= 0x2269c:
            return "chapter"
        if off >= 0x2266c:
            return "camp-name"
        if off == 0x1400:
            return "card-title"
        if off == 0xf64:
            return "camp-menu"
        if off == 0xf50:
            return "target"
        if off in (0xcc4, 0xe64):
            return "slot-heading"
        if off in (0xce0, 0xcf8, 0xd14, 0xe84, 0xe9c, 0xeb8):
            return "slot"
        return "camp-prompt"
    if off >= 0x56c18:
        return "battle-name"
    if off >= 0x56bcc or 0x1348 <= off < 0x1470 or 0x1494 <= off < 0x15fc:
        return "spoils"
    if off >= 0x56b48 or off == 0xebc:
        return "command"
    if off < 0x1000:
        return "cost"
    if off < 0x12f0:
        return "battle-item"
    if off < 0x1348:
        return "notice"
    if off in (0x1470, 0x1488):
        return "reward"
    if off == 0x1638:
        return "level"
    return "result" if off < 0x1638 else "battle-prompt"


def fill(prefix, limit, count=62):
    line = prefix
    for ch in " The quick brown fox jumps over a lazy dog" + "W" * 20 + "Mil":
        if len(line) < count and latin.pixels(line + ch) <= limit:
            line += ch
    return line.rstrip()


def message(e, tag):
    lines = []
    for line in e["jp"].split("[n]"):
        parts = latin.CONTROL.split(line)
        i = next(i for i in range(0, len(parts), 2) if parts[i])
        parts[i] = fill(tag, 220, 23 if e["id"].startswith("PROLOGUE") else 62)
        lines.append("".join(f"[{s}]" if j % 2 else s if j == i else "" for j, s in enumerate(parts)))
    return "[n]".join(lines)


def menu(e, tag):
    g = group(e)
    if g == "card-title":
        return "".join(chr(ord(c) + 0xfee0) for c in tag)
    if g in ("camp-name", "battle-name"):
        return tag + "Fox"
    if g == "choice":
        return fill("        " + tag, 220)
    if e["off"] == 0x3a10:
        return tag + " What?[n]%s[n]%s"
    if g == "reply" and e["room"] >= 64:
        return fill(tag, 220) + "[n]" + fill(tag, 200, 27)
    if e["off"] == 0x39f8:
        return tag + " What?"
    if g == "camp-menu":
        return (tag + " Go[n]") * 5 if e["room"] >= 41 else (tag + " M[n]") * 5
    lines = e["jp"].split("[n]")
    spare = e["room"] - 1 - len(extract.exe_encode("[n]".join(
        tag + "".join(FORMAT.findall(s)) if s else "" for s in lines)))
    extra = max(0, spare // sum(bool(s) for s in lines))
    limit = {"camp-menu": 56, "command": 62, "spoils": 96, "camp-item": 136,
             "camp-equip": 112, "battle-item": 136, "slot": 120, "slot-heading": 175}.get(g, 180)
    return "[n]".join(fill(tag, limit, len(tag) + extra) + "".join(FORMAT.findall(s)) if s else ""
                      for s in lines)


def visible(s, g):
    s = latin.CONTROL.sub(lambda m: r"\n" if m[1] == "n" else "", s)
    # Substitute the widest field used in this template.
    var = {"question": "W" * 22, "slot": "W" * 6, "reward": "W" * 10, "result": "W" * 10}
    return FORMAT.sub(lambda m: "" if m[0].startswith("[") else var[g] if m[0].endswith("s")
                      else "9999" if g in ("reward", "result") else "99", s)


def edits():
    files, rows, keys = {}, [], set()
    num = 0
    for path, disc, data in extract.sources():
        entries = extract.load(path)
        for e in entries:
            n = len(keys)
            if "line" in e:
                tag = f"[{n:04d}]"
                e["en"] = message(e, tag)
            else:
                tag = "[" + chr(65 + num // 26) + chr(65 + num % 26) + "]"
                num += 1
                e["en"] = menu(e, tag)
            if tag in keys:
                raise ValueError(tag)
            keys.add(tag)
            g = group(e)
            if g == "card-title":
                # This lives in the save header, never in an in-game window.
                if len(extract.exe_encode(e["en"])) > 42:
                    raise ValueError(e["id"])
                continue
            if tag not in e["en"]:
                raise ValueError(e["id"])
            rows.append((e["id"], g, visible(e["jp"], g), visible(e["en"], g)))
        files[disc] = (latin.script(data, entries) if "line" in entries[0]
                       else latin.overlay(path.stem, data, entries))
    WORK.mkdir(exist_ok=True, parents=True)
    (WORK / "text.tsv").write_text("#id\tgroup\tjp\ten\n" + "".join(
        "\t".join(row) + "\n" for row in rows), encoding="utf8")
    return files


def capture(scene):
    frames = TOUR[scene]
    out = SHOTS / scene
    cue = OUT.with_suffix(".cue")
    args = [sys.executable, "-X", "utf8"]
    if scene == "ascii":
        args += ["tools/debug/view.py", "--rom", cue, "--out", out, "--raw", "STAGE1B:" + "[n]".join(TORTURE)]
    else:
        args += ["tools/emu_run.py", cue, "--out", out]
        if scene == "smoke":
            args += ["--route", "tools/routes/boot.txt", "--smoke"]
        else:
            args += ["--debugger", "--frames", str(max(frames)), "--script", "tools/debug/warp.lua",
                     "--var", f"SCENE='{scene}'", "--shots", ",".join(map(str, frames))]
    out.mkdir(parents=True, exist_ok=True)
    for shot in out.glob("f*.png"):
        shot.unlink()
    with (out / "run.txt").open("wb") as log:
        rc = subprocess.call(args, stdout=log, stderr=subprocess.STDOUT, cwd=build.ROOT)
    if rc or not (out / "final.png").is_file():
        raise RuntimeError(f"{scene}: see {out / 'run.txt'}")
    print(f"{scene} ok", flush=True)


def verify_ascii():
    from PIL import Image

    im = Image.open(SHOTS / "ascii/f002000.png").convert("RGB")
    for row, line in enumerate(TORTURE):
        x, y = 65, 178 + 16 * row
        for ch in line:
            at = (ord(ch) - 32) * 12 + 1
            width = latin.WIDTH[ch]
            for j, bits in enumerate(latin.FONT[at:at + 11]):
                for i in range(width):
                    white = min(im.getpixel((x + i, y + j))) > 220
                    if white != bool(bits & (128 >> i)):
                        raise ValueError(f"glyph {ch!r} mismatch at {x+i},{y+j}")
            x += width
    print("95 printable glyphs and advances match the in-game frame")


def ink(tag):
    x = 0
    for ch in tag:
        at = (ord(ch) - 32) * 12 + 1
        for j, bits in enumerate(latin.FONT[at:at + 11]):
            for i in range(8):
                if bits & (128 >> i):
                    yield x + i, j
        x += latin.WIDTH[ch]


def find_tag(image, tags):
    """White marker ink on the actual frame. Textured backgrounds can be white too."""
    pix = image.load()
    width, height = image.size
    origins = [(x, y) for x in range(width - 30) for y in range(height - 10)
               if min(pix[x, y]) > 220 and all(min(pix[x+i, y+j]) > 220 for i, j in ink("["))]
    for tag in sorted(tags):
        points = list(ink(tag))
        for x, y in origins:
            if all(x+i < width and min(pix[x+i, y+j]) > 220 for i, j in points):
                return tag
    return None


def check_pixels():
    from PIL import Image

    boxes = {}
    for line in (build.ROOT / "docs/boxes.tsv").read_text("utf8").splitlines():
        if line and not line.startswith("#"):
            name, wrap, maximum, shot, _ = line.split("\t")
            boxes[name] = (wrap, int(maximum), shot)
    keys = {name: set() for name in boxes}
    for line in (WORK / "text.tsv").read_text("utf8").splitlines():
        if line.startswith("#"):
            continue
        id_, name, _, text = line.split("\t")
        wrap, limit, _ = boxes[name]
        if wrap == "px":
            for part in text.split(r"\n"):
                if latin.pixels(part) > limit:
                    raise ValueError(f"{id_}: {latin.pixels(part)}px exceeds {limit}px")
            keys[name].update(re.findall(r"\[(?:[A-Z]{2}|\d{4})\]", text))
    for name, (wrap, _, shot) in boxes.items():
        if wrap == "px" and not find_tag(Image.open(shot).convert("RGB"), keys[name]):
            raise ValueError(f"{name}: no marker in {shot}")
    print(f"{len(boxes)} measured groups, all variable-width markers fit and appear in their proof frames")


def tour(files, jobs):
    digest = hashlib.sha256()
    for data in files.values():
        digest.update(hashlib.sha256(data).digest())
    for file in ("tools/debug/warp.lua", "tools/debug/view.py", "tools/routes/boot.txt"):
        digest.update((build.ROOT / file).read_bytes())
    digest.update(str((TORTURE, TOUR)).encode())
    stamp = WORK / "tour.sha256"
    same = stamp.exists() and stamp.read_text() == digest.hexdigest()
    pending = [s for s, frames in TOUR.items() if not same or not (SHOTS / s / "final.png").exists()
               or any(not (SHOTS / s / f"f{n:06}.png").exists() for n in frames)]
    if pending:
        stamp.unlink(missing_ok=True)
        with ThreadPoolExecutor(jobs) as pool:
            list(pool.map(capture, pending))
    verify_ascii()
    stamp.write_text(digest.hexdigest())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["build", "check"])
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    build.check_rom.check()
    files = edits()
    build.pack(files, OUT)
    print(f"built {OUT}")
    if a.action == "check":
        tour(files, a.jobs)
        check_pixels()
        return subprocess.call([sys.executable, "-X", "utf8", "tools/skill.py", "boxes.py",
                                WORK / "text.tsv", "docs/boxes.tsv"])


if __name__ == "__main__":
    sys.exit(main())
