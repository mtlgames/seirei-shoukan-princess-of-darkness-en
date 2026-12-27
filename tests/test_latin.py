"""The marker build must exercise the same encoding and advances as the fit lint."""
import faulthandler
import struct
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import latin
import marker


def test_ascii_and_commands_do_not_overlap():
    raw = latin.literal(marker.ASCII)
    assert raw == bytes(range(0xa0, 0xff))
    assert latin.encode("[W6]W6[n]cls[WK][cls]") == b"W6\xd7\xb6\r\n\xe3\xec\xf3WKcls"
    assert len(latin.FONT) == 95 * 12
    assert latin.pixels("il") < latin.pixels("MW")
    for ch, width in latin.WIDTH.items():
        start = (ord(ch) - 32) * 12 + 1
        for bits in latin.FONT[start:start + 11]:
            assert (bits << (width - 2)) & 255 == 0
    with pytest.raises(ValueError):
        latin.encode("あ")


def test_newlines_reserve_lf_and_nul():
    entry = {"line": 1, "count": 1, "id": "test", "en": "i" * 62 + "[n]done[WK]"}
    data = b"cls\r\nold\r\nend"
    assert latin.script(data, [entry]) == b"cls\r\n" + latin.encode(entry["en"]) + b"\r\nend"
    with pytest.raises(ValueError, match="62 bytes"):
        latin.script(data, [dict(entry, en="i" + entry["en"])])


def machine(exe):
    """A MIPS CPU with an overlay loaded at 0x80020000, and Unicorn's register names."""
    uc = pytest.importorskip("unicorn")
    from unicorn import mips_const as reg

    cpu = uc.Uc(uc.UC_ARCH_MIPS, uc.UC_MODE_MIPS32)
    # On Windows Unicorn handles a first-chance access violation on initial
    # mapping. pytest's fault handler otherwise dumps a spurious crash trace.
    enabled = sys.platform == "win32" and faulthandler.is_enabled()
    if enabled:
        faulthandler.disable()
    try:
        cpu.mem_map(0, 0x200000)
    finally:
        if enabled:
            faulthandler.enable()
    cpu.mem_write(0x20000, exe[0x800:])
    return cpu, reg


def read_script(exe, script):
    """The text VISUAL.EXE's reader (0x8002FF44) has in the window at the end of a script. Its library calls and the
    command handler are played by Python; a command line moves the pointer to its CR LF."""
    cpu, reg = machine(exe)
    gp, buf, out, back = 0x800AF000, 0x101000, 0x11000, 0x80012000
    memset, strcat, strcpy, command = 0x80036A68, 0x80036AD8, 0x80037698, 0x80030490
    cpu.mem_write(buf, script + b"end")
    cpu.mem_write(gp % 0x200000, bytes(0x200))

    def word(at, value=None):
        if value is None:
            return struct.unpack("<I", cpu.mem_read(at % 0x200000, 4))[0]
        cpu.mem_write(at % 0x200000, struct.pack("<I", value))

    def text(at):
        return bytes(cpu.mem_read(at % 0x200000, 256)).split(b"\0")[0]

    def call(cpu, pc, size, _):
        if pc not in (memset, strcat, strcpy, command):
            return
        a0, a1, a2 = (cpu.reg_read(r) for r in (reg.UC_MIPS_REG_A0, reg.UC_MIPS_REG_A1, reg.UC_MIPS_REG_A2))
        if pc == memset:
            cpu.mem_write(a0 % 0x200000, bytes([a1 & 255]) * a2)
        elif pc == strcat:
            cpu.mem_write(a0 % 0x200000, text(a0) + text(a1) + b"\0")
        elif pc == strcpy:
            cpu.mem_write(a0 % 0x200000, text(a1) + b"\0")
        else:
            if text(a0)[:1] not in (b"W", b""):
                word(gp + 0xC4, 0x80000000 + buf + script.index(b"\r\n", word(gp + 0xC4) % 0x200000 - buf))
            cpu.mem_write(a0 % 0x200000, bytes(3))  # a command leaves no text to draw
        cpu.reg_write(reg.UC_MIPS_REG_PC, cpu.reg_read(reg.UC_MIPS_REG_RA))

    cpu.hook_add(4, call)  # UC_HOOK_CODE
    word(gp + 0xC4, 0x80000000 + buf)
    for _ in range(4 * len(script)):
        if word(gp + 0xC4) % 0x200000 >= buf + len(script):
            return text(out)
        for r, val in [(reg.UC_MIPS_REG_A0, 0x80000000 + out), (reg.UC_MIPS_REG_GP, gp),
                       (reg.UC_MIPS_REG_SP, 0x801F0000), (reg.UC_MIPS_REG_RA, back)]:
            cpu.reg_write(r, val)
        cpu.emu_start(0x8002FF44, back, count=20000)
        assert cpu.reg_read(reg.UC_MIPS_REG_PC) == back
    raise AssertionError("the reader never got to the end")


@pytest.mark.parametrize("lines, shown", [
    (["One", "XA", "Two"], "One\nTwo"),  # was "One\n\nTwo": a voice clip between two lines left a blank row
    (["One", "XA", "Two", "Three"], "One\nTwo\nThree"),
    (["One", "Two", "XA", "Three", "Four"], "Two\nThree\nFour"),  # the window scrolls
    (["One", "Two", "Three", "XA", "Four", "XA", "Five"], "Three\nFour\nFive"),
    (["i" * 62, "XA", "l" * 62], "i" * 62 + "\n" + "l" * 62),
])
def test_a_command_between_two_lines_leaves_no_blank_row(lines, shown):
    path = latin.ROOT / "work/disc/tree/BIN/VISUAL.EXE"
    if not path.exists() or not (latin.ROOT / "tools/armips/armips.exe").exists():
        pytest.skip("needs unpacked disc and armips")
    script = b"\r\n".join(b'XA "PLAY" ( 0 )-( 1 )' if s == "XA" else latin.encode(s + "[WK]" * (i + 1 < len(lines) and
                          lines[i + 1] == "XA")) for i, s in enumerate(lines))
    assert read_script(latin.assemble("VISUAL", path.read_bytes()), script).decode("ascii") == shown


@pytest.mark.parametrize("program, window, record, opened", [
    ("CAMP", 0x8002461C, 0x8003F604, 0x80023344), ("MAIN", 0x8002B994, 0x8004C598, 0x800228D0)])
@pytest.mark.parametrize("rows", [["Game saved."], ["~c832Could not access", "the memory card."], ["Retreat?", ""]])
def test_a_message_window_fits_its_text_and_stands_in_the_middle(program, window, record, opened, rows):
    path = latin.ROOT / f"work/disc/tree/BIN/{program}.EXE"
    if not path.exists() or not (latin.ROOT / "tools/armips/armips.exe").exists():
        pytest.skip("needs unpacked disc and armips")
    cpu, reg = machine(latin.assemble(program, path.read_bytes()))
    cpu.mem_write(0x10000, "\n".join(rows).encode("ascii") + b"\0")
    for r, val in [(reg.UC_MIPS_REG_A0, 1), (reg.UC_MIPS_REG_A1, 16), (reg.UC_MIPS_REG_A2, 100),
                   (reg.UC_MIPS_REG_A3, 0x80010000), (reg.UC_MIPS_REG_SP, 0x80012000), (reg.UC_MIPS_REG_GP, 0x80011000)]:
        cpu.reg_write(r, val)
    cpu.emu_start(window, opened, count=2000)
    assert cpu.reg_read(reg.UC_MIPS_REG_PC) % 2**32 == opened
    x, y, width, height = struct.unpack("<4h", cpu.mem_read(record % 0x200000 + 4, 8))
    assert width == max(latin.pixels(r.removeprefix("~c832")) for r in rows) + 3
    assert abs(x + width / 2 - 160) <= 1
    assert (y, height) == (100, 16 * len(rows) + 3)


def test_name_relocation_and_sizing_hook():
    path = latin.ROOT / "work/disc/tree/BIN/CAMP.EXE"
    if not path.exists() or not (latin.ROOT / "tools/armips/armips.exe").exists():
        pytest.skip("needs unpacked disc and armips")
    data = path.read_bytes()
    name = {"off": 0x2266c, "room": 4, "en": "Long name", "id": "test"}
    patched = latin.overlay("CAMP", data, [name])
    ptr, = struct.unpack_from("<I", patched, 0x3f698 - 0x1f800)
    at = ptr - latin.BASE
    assert patched[at:at + 10] == b"Long name\0"
    assert patched[name["off"]:name["off"] + 4] == bytes(4)
    with pytest.raises(ValueError, match="cannot relocate"):
        latin.overlay("CAMP", data, [dict(name, off=0xc0c, room=44, en="a" * 50)])

    cpu, reg = machine(patched)
    cpu.mem_write(0x10000, b"i\n~c832WW\n\0")
    for r, val in [(reg.UC_MIPS_REG_A0, 0x80010000), (reg.UC_MIPS_REG_A1, 0x80010040),
                   (reg.UC_MIPS_REG_A2, 0x80010044), (reg.UC_MIPS_REG_RA, 0x80011000)]:
        cpu.reg_write(r, val)
    cpu.emu_start(0x800244a4, 0x80011000, count=500)
    assert cpu.reg_read(reg.UC_MIPS_REG_PC) == 0x80011000
    assert struct.unpack("<II", cpu.mem_read(0x10040, 8)) == (2, 2)
