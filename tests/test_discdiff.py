"""tools/discdiff.py: its comparisons fail on a missing, wrong or extra write."""
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import discdiff
import latin

SPRITE = b"ISPRITE ( 10, 13 )-( 832, 243 )"
ENTRY = {"id": "X-001", "jp": "あ[WK]", "en": "Hi", "line": 2, "count": 1}


def script(*lines):
    return b"\r\n".join(lines)


JP = "あWK".encode("cp932")
EN = latin.encode("Hi[WK]")
OLD = script(b"cls", SPRITE, JP, b"W3", b"end", "あとがき".encode("cp932"))
NEW = script(b"cls", SPRITE, EN, b"W3", b"end", "あとがき".encode("cp932"))


def msg(new, sprites={}):
    return discdiff.msg_problems(OLD, new, [ENTRY], sprites)


def test_msg_takes_the_english_and_nothing_else():
    assert msg(NEW) == [] and discdiff.msg_japanese(NEW) == []


def test_msg_reports_a_deleted_or_changed_sprite_and_an_inserted_command():
    assert msg(script(b"cls", EN, b"W3", b"end", "あとがき".encode("cp932")))
    assert msg(NEW.replace(b"( 10,", b"( 11,"))
    assert msg(script(b"cls", SPRITE, b"cls", EN, b"W3", b"end", "あとがき".encode("cp932")))
    assert msg(script(b"cls", SPRITE, EN, b"cls", b"W3", b"end", "あとがき".encode("cp932")))
    assert msg(NEW + b"\r\nextra")


def test_msg_reports_an_untranslated_or_wrong_line():
    assert msg(OLD) and discdiff.msg_japanese(OLD)
    assert msg(NEW.replace(EN, latin.encode("Ho[WK]")))
    assert msg(NEW.replace(EN, latin.encode("Hi")))  # the wait is gone


def test_msg_takes_a_narration_rectangle_only_at_its_site():
    moved = SPRITE + b" moved"
    assert msg(NEW.replace(SPRITE, moved), {1: moved}) == []
    assert msg(NEW, {1: moved})
    assert msg(NEW.replace(SPRITE, moved))


def test_english_must_keep_codes_conversions_and_words():
    fresh = [{"id": "X-001", "jp": "あ[WK]", "line": 2, "count": 1}]
    assert discdiff.script_problems(fresh, [ENTRY]) == []
    assert discdiff.script_problems(fresh, [])
    assert discdiff.script_problems(fresh, [dict(ENTRY, en="")])
    assert discdiff.script_problems(fresh, [dict(ENTRY, en="まだ")])


def exe():
    """A tiny PS-X EXE (one pointer word, one 8-byte slot) and the right build of it, with a long string relocated."""
    old = bytearray(0x900)
    struct.pack_into("<I", old, 0x18, latin.BASE + 0x800)
    struct.pack_into("<I", old, 0x800, latin.BASE + 0x880)
    old[0x880:0x884] = "あ".encode("cp932") + bytes(2)
    new = bytearray(old)
    new[0x8A0] = 1  # the engine patch
    struct.pack_into("<I", new, 0x800, latin.BASE + 0x8B0)
    new[0x880:0x888] = bytes(8)
    new[0x8B0:0x8BA] = b"Holy Water"
    return bytes(old), new, [{"id": "X-880", "off": 0x880, "room": 8, "en": "Holy Water"}], {0x8A0: 1}


def test_exe_takes_a_relocated_string():
    old, new, entries, asm = exe()
    assert discdiff.exe_problems(old, bytes(new), entries, asm, 0x900) == []


def test_exe_reports_a_pointer_back_at_the_cleared_slot():
    old, new, entries, asm = exe()
    struct.pack_into("<I", new, 0x800, latin.BASE + 0x880)
    assert discdiff.exe_problems(old, bytes(new), entries, asm, 0x900)


def test_exe_reports_a_stray_byte_in_the_free_space_and_a_wrong_patch():
    old, new, entries, asm = exe()
    new[0x8F0] = 1
    assert discdiff.exe_problems(old, bytes(new), entries, asm, 0x900)
    old, new, entries, asm = exe()
    new[0x8A0] = 2
    assert discdiff.exe_problems(old, bytes(new), entries, asm, 0x900)


def test_exe_reports_an_untranslated_slot_and_a_string_past_the_free_space():
    old, new, entries, asm = exe()
    assert discdiff.exe_problems(old, old, entries, asm, 0x900)
    assert discdiff.exe_problems(old, bytes(new), entries, asm, 0x8B4)


def test_exe_reports_a_write_the_log_lacks(tmp_path):
    old, new, _, _ = exe()
    log = tmp_path / "X.txt"
    changed = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    log.write_text("".join(f"{i:X} {old[i]:02x} {new[i]:02x} test\n" for i in changed), encoding="utf-8")
    assert discdiff.log_problems(old, bytes(new), log) == []
    new[0x8F0] = 1
    assert discdiff.log_problems(old, bytes(new), log)
    assert discdiff.log_problems(old, old, log)
    assert discdiff.log_problems(old, bytes(new), tmp_path / "none.txt")


def test_a_branch_into_patched_code_is_reported():
    data = bytearray(0x1000)
    struct.pack_into("<I", data, 0x800, 0x10000000 | 4)  # beq zero,zero -> 0x814
    assert discdiff.branches_into(bytes(data), [(0x810, 0x820)])
    assert discdiff.branches_into(bytes(data), [(0x814, 0x820)]) == []


def credits_page():
    """A 4bpp 256x256 TIM with NO02's three palettes: index 0 transparent, 1 opaque black, 2 white."""
    palette = [0x0000, 0x8000, 0x7FFF] + [0] * 13
    clut = struct.pack("<IHHHH48H", 12 + 96, 0, 480, 16, 3, *palette * 3)
    return struct.pack("<II", 16, 8) + clut + struct.pack("<IHHHH", 12 + 32768, 832, 0, 64, 256) + bytes(32768)


def tim_check(tmp_path, monkeypatch, new, made=None):
    old = credits_page()
    monkeypatch.setattr(discdiff.gfx, "OUT", tmp_path)
    discdiff.tim.decode(old)[0].save(tmp_path / "VISUAL_STAFF_NO02.png")
    return discdiff.tim_problems("VISUAL/STAFF/NO02.TIM", old, bytes(new), bytes(made or new))


def test_tim_reports_a_changed_secondary_palette(tmp_path, monkeypatch):
    assert tim_check(tmp_path, monkeypatch, credits_page()) == []
    new = bytearray(credits_page())
    new[0x34:0x74] = bytes(0x40)  # palettes 1 and 2; the preview draws palette 0
    assert tim_check(tmp_path, monkeypatch, new) == ["palettes changed"]  # even if tools/gfx.py wrote it


def test_tim_reports_a_changed_sprite_and_a_pixel_of_the_same_colour(tmp_path, monkeypatch):
    new = bytearray(credits_page())
    new[-1] = 0x10  # the paw print's last pixel: index 0 to 1, both black in the preview
    assert tim_check(tmp_path, monkeypatch, new) == ["the sprites at (224,240) and (240,240) changed"]
    new = bytearray(credits_page())
    new[-32768] = 0x01  # outside the sprites, not what tools/gfx.py made
    assert tim_check(tmp_path, monkeypatch, new, credits_page()) == ["isn't the picture tools/gfx.py makes"]


def test_tim_shape_sees_a_moved_block():
    def tim(x):
        return struct.pack("<IIIHHHH", 16, 2, 16, x, 0, 2, 1) + bytes(4)

    assert discdiff.tim_shape(tim(0)) == discdiff.tim_shape(tim(0))
    assert discdiff.tim_shape(tim(0)) != discdiff.tim_shape(tim(64))
