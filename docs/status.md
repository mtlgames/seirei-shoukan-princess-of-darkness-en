# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate. Phases 0 through 5 passed 2026-12-28.
- **Done:** repo wired; identity build passes (`tools/build.py --identity`: every MSG script and EXE goes through the
  replacement path with its own bytes, and both tracks and the track positions equal the dump's). Recon in
  `docs/re/text.md`, `graphics.md` and `flow.md`. Debug tool in `tools/debug/`: `warp.lua` + `scenes.tsv` (79 scenes
  from a cold boot: intro, after-battle script, battle and camp of all 13 stages, menus, results, level-up, element
  events, talks, ending and credits) and `view.py` (any script line in the game's own box).
- **Script:** `script/` has 1,524 messages and 283 EXE strings. Original format in `docs/re/text.md`.
  `python -X utf8 tools/marker.py check` passed with 23 measured groups, 1,806 on-screen entries, one save
  header, smoke and all 95 ASCII glyphs. See `docs/re/latin.md` and `docs/boxes.tsv`. The engine is in
  `tools/latin.py` and `tools/latin.asm`. Only `build/marker.cue` uses it so far.
- **Next:** phase 6. Copy and adapt the skill's `assets/batches.py`. Use `marker.group(e)`, the measured
  limits and `latin.pixels`. Codes are `[W6]`-style tokens with `[n]` as the free line break. Lines that are
  only full-width punctuation must still count as untranslated. Translate the script and redraw the graphics
  in `docs/re/graphics.md`, then run independent reviews and the story pass. The marker tour covers sample
  windows only. The regular build still needs wiring to the English engine at insertion.
- **Warp notes:** the scenes run at about real time on the interpreter; the whole list takes 20-40 minutes with 6 jobs
  on a shared machine. States land in `work/states/scenes/` (gitignored); from them the skill's `emu.py` works without
  `--debugger` and is much faster. Remake them after code or graphics changes.
- **Not reached by the debug tool:** save overwrite / format prompts and load errors (CAMP messages; they need memory
  card contents, for phase 8 stress saves), battle messages that need a real fight (skill use, MISS, enemy turns),
  the battle menus of later party members. `view.py` covers script files only, not the strings inside the EXEs.
- **Open bugs:** none in the game. PCSX-Redux's recompiler crashes in the opening movie (`docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Not checked by hand: keyboard input in the emulator's window (scripted
  input works). To test, open `tools/pcsx/pcsx-redux.exe`, turn off Dynarec in the CPU settings (the opening movie
  crashes with it), and load a disc.
