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
    cpu.mem_write(0x20000, patched[0x800:])
    cpu.mem_write(0x10000, b"i\n~c832WW\n\0")
    for r, val in [(reg.UC_MIPS_REG_A0, 0x80010000), (reg.UC_MIPS_REG_A1, 0x80010040),
                   (reg.UC_MIPS_REG_A2, 0x80010044), (reg.UC_MIPS_REG_RA, 0x80011000)]:
        cpu.reg_write(r, val)
    cpu.emu_start(0x800244a4, 0x80011000, count=500)
    assert cpu.reg_read(reg.UC_MIPS_REG_PC) == 0x80011000
    assert struct.unpack("<II", cpu.mem_read(0x10040, 8)) == (2, 2)
