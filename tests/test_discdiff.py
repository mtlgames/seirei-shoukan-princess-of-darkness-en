"""tools/discdiff.py: its comparisons fail on a write outside the allowed places."""
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import discdiff


def test_msg_allows_only_text_and_sprite_lines():
    old = b"cmd\r\ntext\r\nISPRITE 1\r\nend"
    entries = [{"line": 1, "count": 1}]
    assert discdiff.msg_problems(old, b"cmd\r\nEnglish\r\nmore\r\nISPRITE 2\r\nend", entries) == []
    assert discdiff.msg_problems(old, b"cmd2\r\ntext\r\nISPRITE 1\r\nend", entries)
    assert discdiff.msg_problems(old, old + b"\r\nextra", entries)


def test_exe_allows_slots_only():
    old = bytes(0x900)  # a PS-X EXE: 0x800 header, then words
    entries = [{"off": 8, "room": 8, "en": "Hi"}]
    new = bytearray(old)
    new[8:10] = b"Hi"  # slot writes only below
    assert discdiff.exe_problems(old, bytes(new), entries, set()) == []
    new[40] = 1
    assert discdiff.exe_problems(old, bytes(new), entries, set())
    assert discdiff.exe_problems(old, bytes(new), entries, {40}) == []
    assert discdiff.exe_problems(old, old + b"x", entries, set())


def test_tim_shape_sees_a_moved_block():
    def tim(x):
        return struct.pack("<IIIHHHH", 16, 2, 16, x, 0, 2, 1) + bytes(4)

    assert discdiff.tim_shape(tim(0)) == discdiff.tim_shape(tim(0))
    assert discdiff.tim_shape(tim(0)) != discdiff.tim_shape(tim(64))
