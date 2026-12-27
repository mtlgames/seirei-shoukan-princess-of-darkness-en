"""QA tour of everything outside the scripts: camp, battle, skill plates, after-battle talk, on both discs.

    python -X utf8 tools/menus.py [CASE ..] [--jobs 8] [--only en|jp] [--list]

A few cold boots (tools/debug/warp.lua + state.lua) leave a savestate a program; each case then plays a short route from
one of them, with RAM pokes (tools/debug/cases.lua) that pick the message, item, unit or skill to show. One emulator plays
many cases, so the tour needs few of the machine's emulator slots. On the English disc tools/debug/drawn.lua logs what
the game drew. Cases whose inputs are unchanged are skipped. Shots: work/qa/menu_run/<en|jp>/<case>/<label>.png.
"""
import argparse
import hashlib
import re
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import build
import extract
import latin
import tour
from skill import SCRIPTS
from tour import ROMS, disc_file

sys.path.append(SCRIPTS)
from pool import current, mark, run_cmd, run_pool

ROOT = build.ROOT
RUNS = ROOT / "work/qa/menu_run"
LUA = [ROOT / "tools/debug" / f for f in ("warp.lua", "state.lua", "cases.lua", "drawn.lua")]
BASE = latin.BASE
NAMES = {"MAIN": 0x56C18, "CAMP": 0x2266C}  # file offset of the first unit name

# ---- savestates: scene, program, frames after its launch, shared data ----
FULL = {0x17C + 4 * i: 99 for i in range(12)}  # 12 kinds of item
FULL |= {0x154 + 4 * i: 9 for i in range(10)}  # 10 kinds of equipment
# seven records from 0x0C, 0x2C bytes each: level, experience, HP, MP ..
PARTY = {0x0C + 0x2C * k + o: v for k in range(7) for o, v in ((0, 99), (4, 99), (8, 999), (12, 999))}
CHARACTERS = 0x4F0CC  # file offset of the playable characters' unit records in MAIN.EXE; the name pointer comes first
STATES = {"camp": ("camp_13", "CAMP", 720, FULL | PARTY), "battle": ("battle_2", "MAIN", 760, FULL)}
STATES |= {f"talk{n}": (f"talk_{n}", "VISUAL", 0, {}) for n in range(1, 6)}

LI = 0x24000000  # addiu rt, zero, imm
A0, A1, A2, A3 = (r << 16 for r in (4, 5, 6, 7))


def call(site, function, x, y, text):
    """Pokes that make the six instructions of a prompt's call site show another message at its own place, waiting for
    a button."""
    high, low = (text + 0x8000) >> 16, text & 0xFFFF
    return {"at": 2, "words": [site, LI | A0 | 1, LI | A1 | x, LI | A2 | y, 0x3C070000 | high,
                               0x0C000000 | (function >> 2 & 0x3FFFFFF), 0x24E70000 | low]}


# message: (file offset, x, y) from its own call site in CAMP.EXE
CAMP_MESSAGES = [(0xC0C, 8, 100), (0xC38, 40, 100), (0xC5C, 56, 100), (0xC90, 48, 100), (0xD34, 40, 100),
                 (0xD68, 96, 100), (0xDB4, 8, 100), (0xDE0, 40, 100), (0xE04, 16, 100), (0xE30, 48, 100),
                 (0xED8, 50, 100), (0xF20, 100, 100), (0x1034, 48, 100), (0x109C, 16, 80), (0x113C, 32, 100),
                 (0x1180, 32, 100), (0x11C0, 32, 100), (0x1200, 32, 100)]
BATTLE_MESSAGES = [(0x12F0, 92, 60), (0x1338, 100, 40)]
TABLES = [(0x8002_0274, 0x40, 12), (0x8002_0574, 0x40, 12)]  # choices, what Fitt says for each
SPIRITS = 0x80020874  # five blocks of 10 first replies and 5 answers, 0x80 bytes each
LOADED = 0x80030150  # code well behind the tables: once it is there, the disc no longer overwrites them


def keys(text):
    """'down circle' -> a route: each key held 5 frames, then 40 to settle ('wait': 200)."""
    out = []
    for k in text.split():
        out += ["200 -"] if k == "wait" else [f"5 {k}", "40 -"]
    return out


def frames(route):
    return sum(int(s.split()[0]) for s in route)


class Case:
    def __init__(self, state, start=20):
        self.state, self.route, self.shots = state, [f"{start} -"], []
        self.pokes, self.fight, self.blob, self.pick, self.card = [], None, None, None, None
        self.name = None

    def go(self, text):
        self.route += keys(text)
        return self

    def grid(self, name, columns):
        """Both rows of an item window: right along the first, back along the second (the cursor stops at the ends)."""
        for col in range(columns):
            self.shot(f"{name} {col + 1:02}").go("right" if col < columns - 1 else "down")
        for col in reversed(range(columns)):
            self.shot(f"{name} {columns + col + 1:02}").go("left")
        return self

    def shot(self, label, wait=20):
        self.route.append(f"{wait} -")
        self.shots.append((frames(self.route), label))
        return self


def cases():
    out = {}

    # camp: every menu, every item's description, the messages
    c = out["camp_menu"] = Case("camp").shot("menu")
    for n in range(5):
        c.shot(f"entry {n + 1}").go("down")
    for name, first, columns in (("items", "down circle", 6), ("equip", "circle", 5)):
        c = out[f"camp_{name}"] = Case("camp").go(first).shot(f"{name}: who")
        c.go("circle wait").grid(name, columns)
    c = out["camp_party"] = Case("camp").go("down circle")
    for n in range(7):
        c.shot(f"party {n + 1}").go("right")
    for off, x, y in CAMP_MESSAGES:
        c = out[f"camp_message_{off:05x}"] = Case("camp")
        c.pokes = [call(0x80026FAC, 0x8002461C, x, y, BASE + off)]
        c.go("down down down down circle").shot(f"CAMP-{off:05x} forced", 60)
    out["camp_start"] = Case("camp").go("down down down down circle").shot("start", 60)

    # memory card: the real thing, on an empty card, one with a damaged file, and an unformatted one
    c = out["camp_files"] = Case("camp").go("down down circle").shot("save, empty card", 300)
    c.go("circle").shot("saved", 500).go("circle circle").shot("save, file 1 used", 400)
    c.go("circle").shot("overwrite", 400).go("circle").shot("overwritten", 500)
    c.go("circle down circle").shot("load", 400).go("circle").shot("load, sure", 400).go("circle").shot("loaded", 500)
    c = out["camp_damaged"] = Case("camp").go("down down circle").shot("save, damaged file", 400)
    c.go("cross").go("down circle").shot("load, damaged file", 400)
    c.card = "damaged"
    c = out["camp_format"] = Case("camp").go("down down circle").shot("format", 500)
    c.go("circle").shot("formatted", 900)
    c.card = "blank"

    # battle: commands, items, prompts, messages, results
    c = out["battle_commands"] = Case("battle")
    for n in range(7):
        c.shot(f"command {n + 1}").go("right")
    c = out["battle_levels"] = Case("battle").go("right right circle")
    c.fight = {"char": 0, "ally": False}  # level 50: all three skill levels are there
    for n in range(3):
        c.shot(f"level {n + 1}").go("right")
    c = out["battle_item_menu"] = Case("battle").go("right right right circle").shot("use").go("right").shot("equip")
    for name, first, columns in (("items", "circle", 6), ("equip", "right circle", 5)):
        out[f"battle_{name}"] = Case("battle").go(f"right right right circle {first}").grid(name, columns)
    out["battle_end"] = Case("battle").go("right right right right circle").shot("end turn", 60)
    c = out["battle_retreat"] = Case("battle").go("right right right right right right circle").shot("retreat", 60)
    c.go("circle").shot("retreated", 400)
    for off, x, y in BATTLE_MESSAGES:
        c = out[f"battle_message_{off:05x}"] = Case("battle")
        c.pokes = [call(0x80032610, 0x8002B994, x, y, BASE + off)]
        c.go("right right right right circle").shot(f"MAIN-{off:05x} forced", 60)
    for n in range(0, 22, 3):
        ids = [min(n + i, 21) + 1 for i in range(3)]
        c = out[f"battle_reward_{n:02}"] = Case("battle")
        c.pokes = [{"at": 2, "words": [0x80032610, LI | A0 | 999, LI | A1 | 3, 0x3C068001, 0x34C61180,
                                       0x0C000000 | (0x80031408 >> 2 & 0x3FFFFFF), 0]},
                   {"at": 2, "words": [0x80011180, *ids]}]
        c.go("right right right right circle").shot(f"reward {ids} forced", 60)

    def won(name, spoils, result=1, exp=None):
        c = out[name] = Case("battle")
        c.pokes = [{"at": 2, "words": [0x80031CBC, 0x03E00008, LI | 0x20000 | result]},
                   {"at": 2, "words": [0x800317A8, LI | 0x130000 | spoils]}]
        if exp:
            c.pokes.append({"at": 2, "words": [0x800318B4, 0x24420000 | exp]})
        return c.go("right right right right circle circle").shot("result", 400)

    for n in range(23):
        won(f"battle_won_{n:02}", n)
    won("battle_lost", 1, result=2)
    c = won("battle_levelup", 1, exp=45)
    c.go("circle").shot("level up", 60)

    # unit names on the status panel, taken from the pointers the build left in the unit tables
    for n, e in enumerate(e for e in extract.load(extract.SCRIPT / "exe/MAIN.json") if e["off"] >= 0x56C18):
        c = out[f"battle_name_{n:02}"] = Case("battle")
        c.name = e["id"]
        c.go("right right circle circle").shot(f"name {e['id']}", 60)  # the panel is drawn again here

    # skill plates: a real fight for each character and level
    for char, who in enumerate(("Fitt", "Prim", "Shura", "Marm", "Silk", "Gaia", "Rena")):
        for level in range(3):
            c = out[f"plate_{char}{level + 1}"] = Case("battle")
            c.fight = {"char": char, "ally": char == 3}
            c.go("right right circle " + "right " * level + "circle").shot(f"{who} level {level + 1} range", 40)
            c.go("right circle circle")
            at = frames(c.route)
            c.route.append("700 -")
            c.pick = (at + 100, at + 690, f"{who} level {level + 1} plate")

    # after-battle talk: every slot of each table holds the line to show, so the dice don't matter
    for spirit in range(5):
        c = out[f"talk_{spirit + 1}_as_is"] = Case(f"talk{spirit + 1}")
        c.route = ["1300 -"]
        c.shot("first reply").go("circle").shot("choice", 100)
        c.go("down circle").shot("Fitt", 400).go("circle").shot("answer", 500)
        for n in range(10):
            c = out[f"talk_{spirit + 1}_{n:02}"] = Case(f"talk{spirit + 1}")
            k = (spirit * 10 + n) % 12
            c.blob = (spirit, n, k)
            c.route = ["1300 -"]
            c.shot("first reply").go("circle").shot("choice, both rows forced", 100)
            c.go("down circle" if k % 2 else "circle").shot("Fitt", 400).go("circle").shot("answer", 500)
    return out


def talk_blob(rom, spirit, n, k):
    """The talk tables of VISUAL.EXE with every slot set: this spirit's first reply n, answer n % 5, choice k and what
    Fitt says for it."""
    exe = disc_file(rom, "BIN/VISUAL.EXE")
    data = bytearray(exe[SPIRITS - BASE - 0x600:SPIRITS - BASE + 75 * 0x80])
    for table, size, count in TABLES:
        at = table - (SPIRITS - 0x600)
        data[at:at + count * size] = data[at + k * size:at + (k + 1) * size] * count
    at = 0x600 + spirit * 15 * 0x80
    slots = [bytes(data[at + i * 0x80:at + (i + 1) * 0x80]) for i in range(15)]
    for i in range(15):
        data[at + i * 0x80:at + (i + 1) * 0x80] = slots[n if i < 10 else 10 + n % 5]
    return SPIRITS - 0x600, exe[LOADED - BASE:LOADED - BASE + 4], bytes(data)


def lua_table(words):
    return ", ".join(f"0x{w:X}" for w in words)


def name_pointers(rom, program):
    """{id: address} of the unit names on this disc: the build may have moved them, so by the pointers to them."""
    exe, refs = disc_file(rom, f"BIN/{program}.EXE"), extract.references(disc_file("jp", f"BIN/{program}.EXE"))
    return {e["id"]: struct.unpack_from("<I", exe, refs[e["off"]][0])[0]
            for e in extract.load(extract.SCRIPT / f"exe/{program}.json")
            if e["off"] >= NAMES[program] and "%" not in e["jp"]}


def watched(rom, program):
    """Addresses of the strings the text function never gets itself: unit names, and the camp's two formats of the
    chapter number, which sprintf reads for the file lists."""
    if program == "VISUAL":
        return []
    formats = [BASE + 0x2269C, BASE + 0x226A4] if program == "CAMP" else []
    return sorted({*name_pointers(rom, program).values(), *formats})


def setup(rom, name, c):
    """(the case as an entry of cases.lua's CASES, the bytes of its blob.bin)"""
    route = ", ".join("{%s, '%s'}" % tuple(s.split()) for s in [*c.route, "10 -"])
    shots = [f for f, _ in c.shots] + (list(range(c.pick[0], c.pick[1], 8)) if c.pick else [])
    parts = [f"name = '{name}'", f"route = {{{route}}}", f"shots = {{{', '.join(f'[{f}] = true' for f in shots)}}}",
             "pokes = {" + ", ".join(f"{{at = {p['at']}, {lua_table(p['words'])}}}" for p in c.pokes) + "}"]
    if c.name:
        parts.append(f"unit = 0x{name_pointers(rom, 'MAIN')[c.name]:X}")
    if c.fight:
        who = struct.unpack_from("<I", disc_file(rom, "BIN/MAIN.EXE"), CHARACTERS + 0x6C * c.fight["char"])[0]
        parts.append(f"fight = {{char = {c.fight['char']}, name = 0x{who:X}, "
                     f"ally = {'true' if c.fight['ally'] else 'nil'}}}")
    data = b""
    if c.blob:
        addr, magic, data = talk_blob(rom, *c.blob)
        parts.append(f"blob = {{file = [[{(RUNS / rom / name / 'blob.bin').as_posix()}]], addr = 0x{addr:X}, "
                     f"when = {{0x{LOADED:X}, 0x{int.from_bytes(magic, 'little'):X}}}}}")
    return "{" + ", ".join(parts) + "}", data


def state_key(rom, name):
    h = hashlib.sha1(repr(STATES[name]).encode())
    for f in LUA[:2]:
        h.update(f.read_bytes())
    for f in ("BIN/CAMP.EXE", "BIN/MAIN.EXE", "BIN/VISUAL.EXE", "BATTLE/NAME.TIM"):
        h.update(disc_file(rom, f))
    return h.hexdigest()


def make_state(job):
    rom, name = job.split("/")
    scene, program, after, pokes = STATES[name]
    out = RUNS / rom / "_state" / name
    out.mkdir(parents=True, exist_ok=True)
    table = "{" + ", ".join(f"[{o}] = {v}" for o, v in pokes.items()) + "}"
    return run_cmd([sys.executable, "-X", "utf8", str(ROOT / "tools/emu_run.py"), str(ROMS[rom]), "--out", str(out),
                    "--debugger", "--frames", "3000", "--script", str(LUA[0]), "--script", str(LUA[1]), "--var",
                    f"SCENE='{scene}'", "--var", f"COMMON_POKES={table}", "--var", f"STOP_AFTER={after}", "--var",
                    f"STOP_PROGRAM='{program}'", "--state-out", str(out / "start.sstate")], out / "run.txt", 300)


def file_name(label):
    return re.sub(r"[^-\w ]", "", label)


def plate_shot(shots, target):
    """Keep the frame of a fight where the plate (x 210-290, y 210-226, a blue field) shows best."""
    from PIL import Image

    def blue(path):
        im = Image.open(path).convert("RGB")
        if im.size != (320, 240):
            return 0
        plate = im.crop((212, 212, 288, 224)).tobytes()
        return sum(1 for r, g, b in zip(*[iter(plate)] * 3) if b > 90 and b > 2 * r and b > 2 * g)

    best = max(shots, key=blue, default=None)
    if best is None or blue(best) < 100:
        return False
    best.rename(target)
    for s in shots:
        s.unlink(missing_ok=True)
    return True


def emulator(rom, out, played, card=None):
    """Play the cases {name: Case}, all from one state, in one emulator. On the English disc with drawn.lua, which
    needs the interpreter's hooks except for VISUAL."""
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    entries = []
    for name, c in played.items():
        entry, blob = setup(rom, name, c)
        entries.append(entry)
        (RUNS / rom / name).mkdir(parents=True, exist_ok=True)
        (RUNS / rom / name / "blob.bin").write_bytes(blob)
    state = next(iter(played.values())).state
    program = STATES[state][1]
    hooks = rom == "en" and program != "VISUAL"
    head = [f"START = [[{(RUNS / rom / '_state' / state / 'start.sstate').as_posix()}]]",
            "CASES = {\n" + ",\n".join(entries) + "\n}", f"PROGRAM = '{program}'",
            f"NAMES = {{{lua_table(watched(rom, program))}}}"]
    (out / "list.lua").write_text("\n".join(head) + "\n", encoding="utf-8")
    scripts = [out / "list.lua", LUA[2], *([LUA[3]] if rom == "en" else [])]
    length = sum(frames(c.route) + 40 for c in played.values()) + 200
    return run_cmd([sys.executable, "-X", "utf8", str(ROOT / "tools/emu_run.py" if hooks else Path(SCRIPTS) / "emu.py"),
                    str(ROMS[rom]), "--out", str(out), "--frames", str(length), "--stall", "200",
                    *(["--debugger"] if hooks else []), *(["--sav", str(card)] if card else []),
                    *(a for s in scripts for a in ("--script", str(s)))], out / "run.txt", 300 + length // 8)


def make_card(rom, kind, out):
    """A memory card image: "blank" was never formatted; "damaged" has a save the game wrote, copied to file 2, and
    file 1 with a wrong sum (files of 0x200 bytes from 0x2200, the sum in the last word)."""
    out.mkdir(parents=True, exist_ok=True)
    card = out / "card.mcd"
    if kind == "blank":
        card.write_bytes(bytes(0x20000))
        return card
    first = Case("camp").go("down down circle").shot("", 300).go("circle").shot("", 500)
    if emulator(rom, out / "save", {"_save": first}):
        return None
    data = bytearray((out / "save/memcard1.mcd").read_bytes())
    if not any(data[0x2200:0x2400]):
        return None
    data[0x2400:0x2600] = data[0x2200:0x2400]
    data[0x2210] ^= 0xFF
    card.write_bytes(data)
    return card


def collect(rom, name, c, out, log):
    """Move a played case's shots and log lines to its own folder. False when something is missing."""
    home = RUNS / rom / name
    for old in home.glob("*.png"):
        old.unlink()
    (home / "log.txt").write_text(log, "utf-8")
    shot = lambda f: out / f"{name}@{f:06d}.png"
    if not all(shot(f).is_file() for f, _ in c.shots):
        return False
    for f, label in c.shots:
        shot(f).rename(home / f"{file_name(label)}.png")
    return not c.pick or plate_shot(sorted(out.glob(f"{name}@*.png")), home / f"{file_name(c.pick[2])}.png")


def play(chunk, table):
    """chunk: (disc, number, case names). 0 when every case has its shots; the finished ones are marked either way."""
    rom, number, names = chunk
    todo = {n: table[n] for n in names if not current(RUNS / rom / n / "done", key(f"{rom}/{n}", table))}
    out = RUNS / rom / "_batch" / number
    kind = table[names[0]].card
    card = make_card(rom, kind, out) if kind else None
    if kind and not card:
        print(f"{rom}/{names[0]}: the game wrote no save", flush=True)
        return 1
    rc = emulator(rom, out, todo, card)
    log = (out / "log.txt").read_text("utf-8", "replace") if (out / "log.txt").is_file() else ""
    played = dict(re.findall(r"^CASE (\S+)\n(.*?)^END \1$", log, re.M | re.S)) if rc == 0 else {}
    missing = 0
    for name, c in todo.items():
        if name in played and collect(rom, name, c, out, played[name]):
            mark(RUNS / rom / name / "done", key(f"{rom}/{name}", table))
        else:
            missing += 1
            print(f"{rom}/{name}: not all shots (emulator exit {rc})", flush=True)
    return rc or int(missing > 0)


def chunks(rom, names, table):
    """The cases to play, by state, cut into runs of about the same length. A case with a card of its own is alone."""
    out = []
    for state in STATES:
        same = [n for n in names if table[n].state == state]
        out += [[n] for n in same if table[n].card]
        most, size = (8000 if rom == "en" and STATES[state][1] != "VISUAL" else 20000), None
        for n in same:
            if table[n].card:
                continue
            length = frames(table[n].route)
            if size is None or size + length > most:
                out.append([])
                size = 0
            out[-1].append(n)
            size += length
    return [(rom, f"{table[c[0]].state}_{c[0]}", tuple(c)) for c in out]


def key(job, table):
    rom, name = job.split("/")
    c = table[name]
    text, blob = setup(rom, name, c)
    h = hashlib.sha1((state_key(rom, c.state) + repr(sorted(vars(c).items(), key=str)) + text).encode() + blob)
    if rom == "en":
        h.update(repr(watched(rom, STATES[c.state][1])).encode())
    for f in LUA[2:4 if rom == "en" else 3]:
        h.update(f.read_bytes())
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="cases, or the start of their names")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--only", choices=list(ROMS))
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    table = cases()
    names = [n for n in table if not a.names or any(n.startswith(p) for p in a.names)]
    if a.list or not names:
        print("\n".join(names) or "no such case")
        return int(not names)
    roms = [a.only] if a.only else list(ROMS)
    states = run_pool([f"{r}/{s}" for r in roms for s in sorted({table[n].state for n in names})], make_state,
                      workers=a.jobs, marker=lambda j: RUNS / j.replace("/", "/_state/") / "done",
                      key=lambda j: state_key(*j.split("/")))
    if bad := [j for j, r in states.items() if r.startswith("FAIL")]:
        print("states failed:", *bad)
        return 1
    jobs = [f"{r}/{n}" for r in roms for n in names]
    fresh = lambda j: current(RUNS / j / "done", key(j, table))
    work = [c for r in roms for c in chunks(r, [n for n in names if not fresh(f"{r}/{n}")], table)]
    run_pool(work, lambda c: play(c, table), workers=a.jobs, cost=lambda c: sum(frames(table[n].route) for n in c[2]))
    failed = [j for j in jobs if not fresh(j)]
    print(f"menu tour: {len(jobs) - len(failed)}/{len(jobs)} ok" + "".join(f"\n  FAILED {j}" for j in failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
