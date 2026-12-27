"""The debug tool's parts that run without the emulator: the string viewer's script, the scene list."""
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.append(str(REPO / "tools" / "debug"))
try:
    import view
except SystemExit:
    pytest.skip("skill not installed", allow_module_level=True)

BOX = "こんにちは".encode("cp932")
MORE = "W6さようなら".encode("cp932")


@pytest.fixture
def tree(tmp_path):
    d = tmp_path / "MSG" / "STAGE_1"
    d.mkdir(parents=True)
    lines = [b'LOAD "A.TIM"', b'XA "PLAY" ( 0 )-( 0 )', b"cls", BOX + b"WK", b"C70", MORE, b"end"]
    (d / "STAGE1B.MSG").write_bytes(b"\r\n".join(lines))
    return tmp_path


def test_each_line_gets_its_own_box_after_the_setup(tree):
    scene, data, boxes = view.build(tree, ["STAGE1B"], None)
    assert scene == "after_1"
    assert boxes == ["STAGE1B:4", "STAGE1B:6"]
    assert data == (b'LOAD "A.TIM"\r\ncls\r\ncls\r\n' + BOX + b"WK\r\ncls\r\n" + MORE + b"WK\r\ncls\r\nWK\r\nend\r\n")


def test_a_range_keeps_only_dialogue_and_raw_text_is_drawn_as_given(tree):
    assert view.build(tree, ["STAGE1B:5-6"], None)[2] == ["STAGE1B:6"]
    _, data, boxes = view.build(tree, [], "STAGE1B:テスト")
    assert boxes == ["raw"] and "テスト".encode("cp932") + b"WK" in data


def test_every_listed_scene_exists_in_the_warp():
    warp = (REPO / "tools" / "debug" / "warp.lua").read_text(encoding="utf-8")
    rows = [ln.split() for ln in (REPO / "tools" / "debug" / "scenes.tsv").read_text(encoding="utf-8").splitlines()
            if ln and not ln.startswith("#")]
    names = [r[0] for r in rows]
    assert len(names) == len(set(names))
    for name in names:
        family = re.sub(r"\d+$", "", name)
        prefix = name.split("_")[0]
        assert f"SCENES.{name} =" in warp or f'SCENES["{family}"' in warp or f'SCENES["{prefix}_"' in warp, name
    assert all(r[1] == "80011200=1" for r in rows)
