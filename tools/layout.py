"""Turn the English as written in script/ into the text the engine takes: line breaks and voice waits.

script/ holds plain prose. A MSG entry's waits (W0-W9, WK) are timed to the Japanese voice clip, so final() puts them
back at the same share of the line, preferring a pause in the English. [n] is only written where a break must fall,
[cls] only where the Japanese clears the window mid-entry. The after-battle talk (VISUAL.EXE) is wrapped the same way.
"""
import re

import latin
import marker

STORY = 220  # px, docs/boxes.tsv
ROWS = 3  # rows the window shows before it scrolls
WAIT = re.compile(r"\[(W[0-9K])\]")
WRAPPED = {"story", "reply"}  # groups final() wraps; every other string keeps its own [n]
FORMAT = marker.FORMAT


def wrap(text, limit=STORY):
    """Greedy word wrap by pixels; leading blanks (a centred line) stay."""
    out = []
    for para in text.split("[n]"):
        line = re.match(" *", para)[0]
        fresh = True
        for word in para.split():
            tried = line + ("" if fresh else " ") + word
            if not fresh and latin.pixels(tried) > limit:
                out.append(line)
                line = word
            else:
                line = tried
            fresh = False
        out.append(line)
    return out


def jp_rows(part):
    """Rows the Japanese takes in the window: 16 characters each."""
    lines = [latin.CONTROL.sub("", s).rstrip("　") for s in part.split("[n]")]
    return sum(max(1, -(-len(s) // 16)) for s in lines)


def parts(jp):
    """The Japanese between window clears; a [cls] that ends the entry clears nothing the player still reads."""
    return re.split(r"\[cls\]\[n\]", re.sub(r"\[cls\]$", "", jp))


def waits(part):
    """[(code, share of the text before it, the Japanese pauses there)]"""
    text, found = "", []
    for i, s in enumerate(WAIT.split(part.replace("[n]", ""))):
        if i % 2:
            found.append((s, len(text), bool(re.search(r"[・…、！？!?　～ー]$", text))))
        else:
            text += s
    size = len(text.rstrip("　"))
    return [(code, min(1, at / size) if size else 0, pause) for code, at, pause in found]


def place(lines, codes):
    """The lines with each wait at the word end nearest to its share of the text."""
    total = sum(map(len, lines))
    spots = [(0, 0, 0, False)]  # (distance from the start, line, column, after punctuation)
    base = 0
    for n, line in enumerate(lines):
        for m in re.finditer(r"\S(?=\s|$)|\.\.\.(?=\w)", line):
            spots.append((base + m.end(), n, m.end(), m[0][-1] in ".,!?-)\""))
        base += len(line)
    put, low = [], 0
    for code, share, pause in codes:
        if share == 0:
            best = 0
        elif share == 1:
            best = len(spots) - 1
        else:
            best = min(range(low, len(spots)),
                       key=lambda i: abs(spots[i][0] - share * total) - spots[i][3] * (14 if pause else 6))
        low = max(low, best)
        put.append((spots[low][1:3], code))
    out = list(lines)
    for (n, col), code in reversed(put):
        out[n] = out[n][:col] + f"[{code}]" + out[n][col:]
    return out


def final(e):
    """The entry's English with its breaks and waits, ready for latin.script / latin.overlay."""
    g = marker.group(e)
    if g not in WRAPPED:
        return e["en"]
    if g == "reply":
        return "[n]".join(wrap(e["en"]))
    jp, en = parts(e["jp"]), e["en"].split("[cls]")
    if len(jp) != len(en):
        raise ValueError(f"{len(en) - 1} [cls], the Japanese has {len(jp) - 1}")
    codes = [waits(a) for a in jp]
    for page in codes[:-1]:  # wiped without a button: the last wait has to come after the last word, or nobody reads it
        if page:
            page[-1] = (page[-1][0], 1, page[-1][2])
    done = ["[n]".join(place(wrap(b), c)) for c, b in zip(codes, en)]
    return "[cls][n]".join(done) + ("[cls]" if e["jp"].endswith("[cls]") else "")


def limits():
    """{group: (px or none, limit)} from docs/boxes.tsv."""
    rows = [s.split("\t") for s in (latin.ROOT / "docs/boxes.tsv").read_text("utf8").splitlines()
            if s and not s.startswith("#")]
    return {r[0]: (r[1], int(r[2])) for r in rows}


LIMITS = limits()


def problems(e, widest):
    """What keeps the entry's English out of its box or slot. widest: {group: text a %s shows}."""
    g = marker.group(e)
    try:
        text = final(e)
    except (ValueError, KeyError) as error:
        return [str(error)]
    if g == "story":
        out = []
        for a, b in zip(parts(e["jp"]), re.sub(r"\[cls\]$", "", text).split("[cls][n]")):
            rows, allowed = b.count("[n]") + 1, max(ROWS, jp_rows(a))
            if rows > allowed:
                out.append(f"{rows} rows, {allowed} fit")
        for line in latin.CONTROL.sub(lambda m: "\n" if m[1] == "n" else "", text).split("\n"):
            if latin.pixels(line) > STORY:
                out.append(f"{latin.pixels(line)}px in {STORY}: {line!r}")
            if len(line) > 62:
                out.append(f"over 62 bytes: {line!r}")
        want = WAIT.findall(e["jp"])
        if WAIT.findall(text) != want:
            out.append("waits differ from the Japanese")
        return out
    if g == "card-title":
        return [] if len(text.encode("cp932")) <= 42 and all(c == "　" or "！" <= c <= "～" for c in text) else [
            "save title: full-width characters only, 42 bytes"]
    wrap_kind, limit = LIMITS[g]
    out = []
    shown = FORMAT.sub(lambda m: "" if m[0].startswith("[") else widest.get(g, "") if m[0].endswith("s") else
                       "9999" if g in ("reward", "result") else "99", text)
    for line in shown.split("[n]"):
        size = latin.pixels(line) if wrap_kind == "px" else len(line)
        if size > limit:
            out.append(f"{size} in the {limit} of {g}: {line!r}")
    rows, allowed = shown.count("[n]"), e["jp"].count("[n]")
    if g == "reply":
        allowed = ROWS - 1
    if rows > allowed or g != "reply" and rows != allowed:
        out.append(f"{rows + 1} rows, {allowed + 1} wanted")
    indexed = e["id"].startswith("VISUAL")  # talk records and lui strings: no pointer word to move
    if indexed and len(text.replace("[n]", "\n")) >= e["room"]:
        out.append(f"{len(text.replace('[n]', '.'))} bytes, {e['room'] - 1} fit the slot")
    return out
