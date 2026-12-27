"""tools/gfx.py: the redrawn pictures keep their format, and the scripts show each narration paragraph whole."""
import re
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import build
import gfx
import phase6_check

TREE = build.DISC / "tree"
disc = pytest.mark.skipif(not TREE.is_dir(), reason="no unpacked disc")


def test_paragraphs_fit_and_dont_overlap():
    for name in gfx.TEXT["narration"]:
        end = 0
        for (top, height), (_, text) in zip(gfx.rects(name), gfx.TEXT["narration"][name], strict=True):
            assert top >= end and height == 12 * len(gfx.paragraph(text))
            assert " ".join(gfx.paragraph(text)) == text
            end = top + height
        assert end <= 256


@disc
def test_pack_is_the_inverse_of_pixels():
    for name in ("BATTLE/NAME.TIM", "VISUAL/TITLE/TITLE01.TIM", "VISUAL/STAFF/NO02.TIM"):
        data = (TREE / name).read_bytes()
        assert gfx.pack(data, gfx.pixels(data)) == data


@disc
def test_pictures_keep_size_and_place():
    files = gfx.files()
    assert phase6_check.survey() == set(files)
    for name, data in files.items():
        old = (TREE / name).read_bytes()
        assert len(data) == len(old) and data[:20] == old[:20] and data != old


@disc
def test_plate_lettering_stays_inside_the_frame():
    old = gfx.pixels((TREE / "BATTLE/NAME.TIM").read_bytes())
    new = gfx.pixels(gfx.plates((TREE / "BATTLE/NAME.TIM").read_bytes()))
    cells = [(x, y) for y in range(0, 112, 16) for x in (0, 80, 160)]
    for j in range(16):
        for i in range(80):
            if 2 <= j < 14 and 3 <= i < 78:
                continue
            drawn = [old[y + j][x + i] for x, y in cells]
            frame = max(set(drawn), key=drawn.count)
            assert {new[y + j][x + i] for x, y in cells} == {frame}, (i, j)


def test_pictures_follow_the_glossary():
    pairs = gfx.TEXT["plates"] + gfx.TEXT["titles"] + sum(gfx.TEXT["narration"].values(), [])
    terms = batches.glossary()
    for jp, en in pairs:
        found = batches.problems({"id": "PICTURE", "line": 1, "jp": jp}, en, terms)
        assert not [f for f in found if f.startswith("glossary")], en


@disc
def test_narration_and_cards_are_read_where_the_scripts_show_them():
    for path in (TREE / "MSG").rglob("*.MSG"):
        lines = path.read_bytes().split(b"\r\n")
        shown = [(m[1].decode(), n) for n, line in enumerate(lines, 1)
                 if (m := re.match(rb'LOAD "VISUAL\\(?:NA|TITLE)\\(\w+)\.TIM"', line))]
        listed = batches.pictures(path.stem)
        assert list(dict.fromkeys(e["id"].partition("-")[0] for e in listed)) == [name for name, _ in shown]
        for name, line in shown:
            assert name.startswith("TITLE") or {e["line"] for e in listed if e["id"].startswith(name)} == {line}


@disc
def test_scripts_show_the_english_paragraphs():
    for path, names in (("MSG/PROLOGUE.MSG", ["NA1", "NA2"]), ("MSG/STAGE_13/STAGE13B.MSG", ["ENDING"])):
        old = (TREE / path).read_bytes()
        new = gfx.show(path, old)
        shown = [(int(v), int(h)) for h, v in re.findall(rb"\)-\( 255, (\d+) \)-\( 0, (\d+) \)-\( 0, 0, 0 \)-\( 0, 0 \)", new)]
        assert shown == [r for n in names for r in gfx.rects(n)]
        changed = [a for a, b in zip(old.split(b"\r\n"), new.split(b"\r\n"), strict=True) if a != b]
        assert all(line.startswith(b"ISPRITE") for line in changed)
    assert gfx.show("x", b"cls\r\nWK") == b"cls\r\nWK"
