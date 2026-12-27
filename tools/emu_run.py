"""Run a skill script (default emu.py) with PCSX-Redux on its interpreter instead of its recompiler.

    python -X utf8 tools/emu_run.py ROM.cue --out DIR ...            # emu.py
    python -X utf8 tools/emu_run.py play.py SESSION ...              # another skill script

This game crashes PCSX-Redux's dynarec (0xC0000005 / 0xC0000374) during the opening movie, on the original disc too;
the interpreter plays it. emu.py always passes -dynarec to the QA fork, so the flag is swapped as the emulator starts.
Only emulators started by this process are covered: a script that starts emu.py as a child process is not.
"""
import runpy
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SCRIPTS


def interpreter(cmd):
    """PCSX-Redux on a disc: -dynarec swapped. A child emu.py (scene_states.py starts one per scene): started through
    this file instead, so its emulator gets the swap too. Any other command unchanged."""
    if not isinstance(cmd, (list, tuple)):
        return cmd
    if "-loadiso" in cmd:
        return ["-interpreter" if x == "-dynarec" else x for x in cmd]
    return [__file__ if Path(str(x)) == Path(SCRIPTS) / "emu.py" else x for x in cmd]


class Popen(subprocess.Popen):
    def __init__(self, args, *rest, **kw):
        super().__init__(interpreter(args), *rest, **kw)


def main(argv):
    script = "emu.py"
    if argv and (Path(SCRIPTS) / argv[0]).is_file() and argv[0].endswith(".py"):
        script, argv = argv[0], argv[1:]
    path = Path(SCRIPTS) / script
    subprocess.Popen = Popen
    sys.path.insert(0, SCRIPTS)
    sys.argv = [str(path), *argv]
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    main(sys.argv[1:])
