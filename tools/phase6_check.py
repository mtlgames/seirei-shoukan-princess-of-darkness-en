"""Phase 6 check: the script is translated and clean, the story pass is current, the pictures are redrawn.

    python -X utf8 tools/phase6_check.py

Runs `batches.py lint`, `gfx.py check` and the story-pass gate (qa_gate.py), encodes every script and EXE the way the
build does, and compares the redrawn files with the "To redraw" table of docs/re/graphics.md.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))


def survey():
    """The disc paths in the table of docs/re/graphics.md, ranges such as TITLE01-13 spelled out."""
    table = (ROOT / "docs/re/graphics.md").read_text("utf8").split("## To redraw")[1].split("\n## ")[0]
    out, folder = set(), ""
    for cell in re.findall(r"^\| (`.+?) \|", table, re.M):
        for name in re.findall(r"`([^`]+)`", cell):
            folder = name.rpartition("/")[0] or folder
            stem = name.rpartition("/")[2].removesuffix(".TIM")
            r = re.fullmatch(r"([A-Z]+)(\d+)-(?:[A-Z]+)?(\d+)", stem)
            names = [f"{r[1]}{n:02}" for n in range(int(r[2]), int(r[3]) + 1)] if r else [stem]
            out |= {f"{folder}/{n}.TIM" for n in names}
    return out


def main():
    failed = []
    story = "work/qa/story"
    for args in (["tools/batches.py", "lint"], ["tools/gfx.py", "check"],
                 ["tools/skill.py", "qa_gate.py", "check", f"{story}/manifest.tsv", f"{story}/verdicts"]):
        print("==", *args, flush=True)
        if subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode:
            failed.append(" ".join(args[:2]))
    import build

    files = build.edits()  # raises on text that doesn't encode or fit its file
    missing = sorted(survey() - set(files))
    if missing or not survey():
        failed.append(f"pictures of the survey not redrawn: {missing}")
    print(f"== {len(files)} files encode, {len(survey())} surveyed pictures redrawn")
    print("phase 6: " + (f"FAILED ({'; '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
