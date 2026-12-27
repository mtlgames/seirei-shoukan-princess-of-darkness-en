"""Phase 7 check: the one-command check, a fresh build, only allowed writes on the disc, the story pass current and
docs/polish.md fully ticked.

    python -X utf8 tools/phase7_check.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    failed = []
    for args in (["tools/check.py"], ["tools/phase6_check.py"], ["tools/build.py"], ["tools/discdiff.py"]):
        print("==", *args, flush=True)
        if subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode:
            failed.append(args[0])
            if args[0] == "tools/build.py":
                break  # nothing current to compare
    if open_items := sum(line.startswith("- [ ]") for line in (ROOT / "docs/polish.md").read_text("utf8").splitlines()):
        failed.append(f"docs/polish.md: {open_items} open")
    print("phase 7: " + (f"FAILED ({'; '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
