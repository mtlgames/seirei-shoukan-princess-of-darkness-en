"""Phase 8 check: the built disc boots, every page, menu, message and picture was shot from it, and every shot passed.

    python -X utf8 tools/phase8_check.py

1. the one-command check and a fresh build
2. smoke: a cold boot to the title screen
3. the QA tours on the English and the original disc (runs whose inputs did not change are skipped)
4. the contact sheets made anew, text coverage (docs/text_unshown.tsv holds the waivers), centred text
5. the visual-QA verdicts: current, for this very build, and none open
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS

BUILD = "build/seirei_en.bin"
MANIFEST = "work/qa/manifest.tsv"
GATE = str(Path(SCRIPTS) / "qa_gate.py")
STEPS = [  # commands of one step don't depend on each other and run side by side; the tours take the emulator slots
    [["tools/check.py"], ["tools/build.py"]],
    [["tools/emu_run.py", "build/seirei_en.cue", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"],
     ["tools/tour.py"]],
    [["tools/menus.py"]],
    [["tools/sheets.py"], ["tools/cover.py"], ["tools/centred.py"]],
    [[GATE, "init", MANIFEST, "work/qa/tour", "--glob", "*.png", "--build", BUILD]],
    [[GATE, "check", MANIFEST, "work/qa/verdicts", "--polish", "docs/polish.md"]],
]


def main():
    for step in STEPS:
        runs = [(c, subprocess.Popen([sys.executable, "-X", "utf8", *c], cwd=ROOT, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT)) for c in step]
        failed = []
        for command, run in runs:
            text = run.communicate()[0].decode("utf-8", "replace").strip().splitlines()
            print("==", Path(command[0]).name, *command[1:2], f"exit {run.returncode}")
            print("\n".join(text if run.returncode else text[-1:]), flush=True)
            if run.returncode:
                failed.append(Path(command[0]).name)
        if failed:  # what follows would judge something else than this build
            print(f"phase 8: FAILED ({', '.join(failed)})")
            return 1
    print("phase 8: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
