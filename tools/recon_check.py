"""Phase 1 check: the recon notes exist and their claims about the disc still hold.

    python -X utf8 tools/recon_check.py

Needs work/disc/tree (tools/build.py makes it). It proves the claims the next phases build on, not that the
survey is complete: phase 4's extractor and phase 8's tours do that.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
# (EXE, file offset, the string there)
STRINGS = [("CAMP", 0x944, "パープルプルーン"), ("CAMP", 0x2269C, "第%d話"), ("MAIN", 0x56B94, "攻撃"),
           ("MAIN", 0x56C24, None), ("VISUAL", 0xA74, "　　俺の作戦ミスだ"), ("VISUAL", 0x39F8, "何て言おう？")]
KROM = bytes.fromhex("b0000a240800400151000924")  # Krom2RawAdd stub (B0:51)


def main():
    if not TREE.is_dir():
        subprocess_build()
    errors = []
    for doc in ("text.md", "graphics.md"):
        if not (ROOT / "docs/re" / doc).is_file():
            errors.append(f"docs/re/{doc} missing")
    scripts = sorted((TREE / "MSG").rglob("*.MSG"))
    if len(scripts) != 32:
        errors.append(f"{len(scripts)} MSG scripts, notes say 32")
    for path in scripts:
        try:
            path.read_bytes().decode("cp932")
        except UnicodeDecodeError as e:
            errors.append(f"{path.name}: not cp932 at {e.start}")
    for exe, off, text in STRINGS:
        data = (TREE / "BIN" / f"{exe}.EXE").read_bytes()
        if text and not data[off:].startswith(text.encode("cp932")):
            errors.append(f"{exe} {off:#x}: expected {text}")
        load = struct.unpack_from("<I", data, 0x18)[0]
        if not text and struct.pack("<I", load + off - 0x800) not in data:
            errors.append(f"{exe} {off:#x}: no pointer word to it")
    for exe in ("CAMP", "MAIN", "VISUAL"):
        if KROM not in (TREE / "BIN" / f"{exe}.EXE").read_bytes():
            errors.append(f"{exe}: no Krom2RawAdd stub")
    graphics = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    pictures = ["BATTLE/NAME.TIM", "VISUAL/NA/NA1.TIM", "VISUAL/NA/NA2.TIM", "VISUAL/NA/ENDING.TIM",
                "VISUAL/STAFF/STAFF.TIM", "VISUAL/TITLE/TITLE13.TIM"]
    for name in pictures:
        if not (TREE / name).is_file():
            errors.append(f"{name} missing from the disc")
    for name in ("BATTLE/NAME.TIM", "VISUAL/TITLE/TITLE01-13.TIM", "VISUAL/STAFF/NO00-NO08.TIM"):
        if name not in graphics:
            errors.append(f"docs/re/graphics.md does not list {name}")
    for e in errors:
        print(e)
    print("recon check: " + ("FAILED" if errors else "ok"))
    return 1 if errors else 0


def subprocess_build():
    import subprocess
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/build.py")], cwd=ROOT, check=True)


if __name__ == "__main__":
    sys.exit(main())
