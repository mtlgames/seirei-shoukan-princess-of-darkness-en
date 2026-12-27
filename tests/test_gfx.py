"""tools/gfx.py: the redrawn pictures keep their format, and the scripts show each narration paragraph whole."""
import re
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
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
def test_scripts_show_the_english_paragraphs():
    for path, names in (("MSG/PROLOGUE.MSG", ["NA1", "NA2"]), ("MSG/STAGE_13/STAGE13B.MSG", ["ENDING"])):
        old = (TREE / path).read_bytes()
        new = gfx.show(path, old)
        shown = [(int(v), int(h)) for h, v in re.findall(rb"\)-\( 255, (\d+) \)-\( 0, (\d+) \)-\( 0, 0, 0 \)-\( 0, 0 \)", new)]
        assert shown == [r for n in names for r in gfx.rects(n)]
        changed = [a for a, b in zip(old.split(b"\r\n"), new.split(b"\r\n"), strict=True) if a != b]
        assert all(line.startswith(b"ISPRITE") for line in changed)
    assert gfx.show("x", b"cls\r\nWK") == b"cls\r\nWK"
