# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: not started. Phase 0 (setup) done 2026-12-28.
- **Done:** repo wired (hooks, dump hashes, emulator, disc tools); `tools/build.py` repacks both tracks byte-identical
  (`--identity`, 9 s); `tools/routes/boot.txt` reaches the title screen from a cold boot in about 10 s.
- **Next:** phase 1. What setup already showed:
  - Unpacked disc in `work/disc/tree/`: loader `SLPS_012.71`, programs in `BIN/` (OPENING, TITLE, MAIN, CAMP, VISUAL
    .EXE), text candidates in `MSG/` (`PROLOGUE.MSG`, `ELEMENT/`, `STAGE_1`..`STAGE_13`), pictures as .TIM
    (`BATTLE/FONT1.TIM` and `NAME.TIM` look like font and name graphics: a guess from the names), movie
    `XA/OPENING.STR`, voices or music in `XA/*.XA`.
  - From the title, Start leads to a Japanese text prologue, then the game (`work/diag/d1/sheet.png`).
  - Cold boots go through `tools/emu_run.py` (interpreter); from a state past the title use the skill's `emu.py`
    (recompiler, about 5x faster). `work/states/title.state` is the title screen; both `work/` files are local only.
  - `scene_states.py` and other skill tools that boot the disc need the interpreter too: `tools/emu_run.py SCRIPT ...`
    covers emulators started in the same process only.
- **Open bugs:** none in the game. PCSX-Redux's recompiler crashes in the opening movie (`docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Not checked by hand: keyboard input in the emulator's window (scripted
  input works). To test, open `tools/pcsx/pcsx-redux.exe`, turn off Dynarec in the CPU settings (the opening movie
  crashes with it), and load a disc.
