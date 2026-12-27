"""The one-command check (the pre-commit hook runs it): dump hash, every test, the script lint and the
redrawn pictures. The steps don't depend on each other, so they run side by side.

Exit 1 if any step fails. A clone without the dump skips the hash step; a wrong dump still fails.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    steps = [["-m", "pytest", "-q", "tests"]]
    if any((ROOT / "rom").glob("*.bin")):
        steps.append(["tools/check_rom.py"])
    else:
        print("no dump in rom/: hash check skipped")
    if (ROOT / "tools/batches.py").exists():
        steps.append(["tools/batches.py", "lint"])
    if (ROOT / "work/disc/tree").is_dir():
        steps.append(["tools/gfx.py", "check"])
    runs = [(" ".join(s), subprocess.Popen([sys.executable, "-X", "utf8", *s], cwd=ROOT, stdout=subprocess.PIPE,
                                           stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"))
            for s in steps]
    failed = []
    for name, run in runs:
        text = run.communicate()[0]
        print(f"== {name}\n{text.rstrip()}", flush=True)
        if run.returncode:
            failed.append(name)
    print("check: " + (f"FAILED ({'; '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
