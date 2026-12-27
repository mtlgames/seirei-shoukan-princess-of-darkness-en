"""tools/emu_run.py swaps the CPU core for PCSX-Redux only."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
try:
    import emu_run
except SystemExit:
    pytest.skip("skill not installed", allow_module_level=True)


def test_emulator_gets_the_interpreter():
    cmd = ["pcsx-redux.main", "-loadiso", "game.cue", "-no-debugger", "-dynarec"]
    assert emu_run.interpreter(cmd) == ["pcsx-redux.main", "-loadiso", "game.cue", "-no-debugger", "-interpreter"]


def test_a_child_emu_py_starts_through_emu_run():
    cmd = ["python", "-X", "utf8", str(Path(emu_run.SCRIPTS) / "emu.py"), "game.cue"]
    assert emu_run.interpreter(cmd) == ["python", "-X", "utf8", emu_run.__file__, "game.cue"]


def test_other_commands_are_untouched():
    assert emu_run.interpreter(["taskkill", "-dynarec"]) == ["taskkill", "-dynarec"]
    assert emu_run.interpreter("a string -dynarec") == "a string -dynarec"
