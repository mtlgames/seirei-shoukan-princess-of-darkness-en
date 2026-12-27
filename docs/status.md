# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract: not started. Phases 0 (setup), 1 (recon), 2 (debug tool) and 3 (identity build) done
  2026-12-28.
- **Done:** repo wired; identity build passes (`tools/build.py --identity`: every MSG script and EXE goes through the
  replacement path with its own bytes, and both tracks and the track positions equal the dump's). Recon in
  `docs/re/text.md`, `graphics.md` and `flow.md`. Debug tool in `tools/debug/`: `warp.lua` + `scenes.tsv` (79 scenes
  from a cold boot: intro, after-battle script, battle and camp of all 13 stages, menus, results, level-up, element
  events, talks, ending and credits) and `view.py` (any script line in the game's own box).
- **Next:** phase 4, extraction to `script/` with a roundtrip test (set it as the phase-4 check). Text sources:
  `docs/re/text.md`; the EXE string ranges there are from a scan and phase 4 must prove them complete.
- **Warp notes:** the scenes run at about real time on the interpreter; the whole list takes 20-40 minutes with 6 jobs
  on a shared machine. States land in `work/states/scenes/` (gitignored); from them the skill's `emu.py` works without
  `--debugger` and is much faster. Remake them after code or graphics changes.
- **Not reached by the debug tool:** save overwrite / format prompts and load errors (CAMP messages; they need memory
  card contents, for phase 8 stress saves), battle messages that need a real fight (skill use, MISS, enemy turns),
  the battle menus of later party members. `view.py` covers script files only, not the strings inside the EXEs.
- **For phase 5:** English lines can't start with an ASCII letter (read as a command), the reader cuts at 16
  two-byte steps into 32-byte buffers; details in `docs/re/text.md`. `view.py` needs the English reader added.
- **Open bugs:** none in the game. PCSX-Redux's recompiler crashes in the opening movie (`docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Not checked by hand: keyboard input in the emulator's window (scripted
  input works). To test, open `tools/pcsx/pcsx-redux.exe`, turn off Dynarec in the CPU settings (the opening movie
  crashes with it), and load a disc.
