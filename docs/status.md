# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: not started. Phases 0 (setup) and 1 (recon) done 2026-12-28.
- **Done:** repo wired; `tools/build.py` repacks both tracks byte-identical (`--identity`, 9 s);
  `tools/routes/boot.txt` reaches the title screen from a cold boot in about 10 s. Recon in `docs/re/text.md`
  (script format, renderer, EXE strings, free-space candidates) and `docs/re/graphics.md` (pictures to redraw).
- **Next:** phase 2, the debug tool: reach every stage (13, parts A and B), the element events, camp, battle,
  ending and credits from a cold boot, plus a string viewer. Leads:
  - `VISUAL.EXE` runs one `MSG/*.MSG` script: it builds the file name around 0x8002FE0C-0x8002FF24 from two
    arguments (kind and number) and loads it at 0x80101000. Forcing those arguments is the likely warp and the
    likely string viewer (edit the script text in RAM at 0x80101000, then let the reader draw it).
  - Which program runs when (`OPENING`, `TITLE`, `VISUAL`, `CAMP`, `MAIN`) and how they pass the stage number is
    not mapped yet: start at `SLPS_012.71`.
  - From the title, Start leads to a Japanese prologue, then the game (`work/diag/d1/sheet.png`).
  - Cold boots go through `tools/emu_run.py` (interpreter); from a state past the title use the skill's `emu.py`
    (recompiler, about 5x faster). `work/states/title.state` is the title screen; both `work/` files are local only.
  - `scene_states.py` and other skill tools that boot the disc need the interpreter too: `tools/emu_run.py SCRIPT ...`
    covers emulators started in the same process only.
- **For phase 5:** English lines can't start with an ASCII letter (read as a command), the reader cuts at 16
  two-byte steps into 32-byte buffers; details in `docs/re/text.md`.
- **Open bugs:** none in the game. PCSX-Redux's recompiler crashes in the opening movie (`docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Not checked by hand: keyboard input in the emulator's window (scripted
  input works). To test, open `tools/pcsx/pcsx-redux.exe`, turn off Dynarec in the CPU settings (the opening movie
  crashes with it), and load a disc.
