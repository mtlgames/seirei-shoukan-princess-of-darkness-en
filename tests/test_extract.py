"""tools/extract.py: codes and grouping, and (with the dump) that script/ covers and rebuilds every text file."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import extract


def test_msg_codes_roundtrip():
    line = "W3オW9レW9　W5旅に出るよ・・・WKcls".encode("cp932")
    assert extract.msg_decode(line) == "[W3]オ[W9]レ[W9]　[W5]旅に出るよ・・・[WK][cls]"
    assert extract.msg_encode(extract.msg_decode(line)) == [line]


def test_msg_unknown_code_is_an_error():
    with pytest.raises(ValueError):
        extract.msg_decode("やあ&&".encode("cp932"))


def test_msg_entries_split_at_button_waits_and_commands():
    data = "\r\n".join(["cls", "W4一行目", "二行目WK", "三行目WK", 'XA "PLAY" ( 0 )-( 1 )', "四行目", "end", "注"])
    data = data.encode("cp932")
    entries = extract.msg_entries("T", data)
    assert [(e["line"], e["count"], e["jp"]) for e in entries] == [
        (1, 2, "[W4]一行目[n]二行目[WK]"), (3, 1, "三行目[WK]"), (5, 1, "四行目")]
    assert extract.rebuild("T.MSG", data, entries) == data
    assert extract.uncovered("T.MSG", data, entries[1:]) != []


def test_exe_codes_and_slot():
    raw = "はい…~c832○\n%d".encode("cp932")
    assert extract.exe_decode(raw) == "はい…[~c832]○[n]%d"
    assert extract.exe_encode(extract.exe_decode(raw)) == raw
    entry = {"id": "T-0", "off": 0, "room": 4, "jp": "ああ", "en": ""}
    with pytest.raises(ValueError):  # no room for the terminator
        extract.rebuild("BIN/T.EXE", bytes(8), [entry])


@pytest.mark.skipif(not (extract.build.DISC / "tree").is_dir(), reason="needs the unpacked disc")
def test_script_matches_the_disc_and_rebuilds_it():
    assert extract.problems() == []
