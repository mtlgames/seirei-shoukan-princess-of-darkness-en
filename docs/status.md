# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build: not started. Phases 0 (setup), 1 (recon), 2 (debug tool),
  3 (identity build) and 4 (extract) done 2026-12-28.
- **Done:** repo wired; identity build passes (`tools/build.py --identity`: every MSG script and EXE goes through the
  replacement path with its own bytes, and both tracks and the track positions equal the dump's). Recon in
  `docs/re/text.md`, `graphics.md` and `flow.md`. Debug tool in `tools/debug/`: `warp.lua` + `scenes.tsv` (79 scenes
  from a cold boot: intro, after-battle script, battle and camp of all 13 stages, menus, results, level-up, element
  events, talks, ending and credits) and `view.py` (any script line in the game's own box).
- **Script:** `tools/extract.py` wrote `script/` (1,524 messages, 283 EXE strings; format and limits in
  `docs/re/text.md`). `extract.rebuild(disc_path, data, entries, "en")` puts text back in place; the build does not
  call it yet, and EXE strings longer than their slot still need relocating.
- **Next:** phase 5: English reader and variable-width font, marker build, box widths (`boxes.py`). When copying the
  skill's `batches.py` (phase 6): codes are `[W6]`-style tokens with `[n]` as the free line break, and lines that are
  only full-width punctuation must still count as untranslated.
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
