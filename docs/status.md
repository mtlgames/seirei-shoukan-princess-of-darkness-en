# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check. Phases 0 through 6 passed 2026-12-28.
- **Done:** all 1,807 entries of `script/` are English and lint clean; every Critical and Important finding of the
  codex line review is fixed (the save title is a ruling, D11); story pass ok on all 9 chapters. All 27 pictures with Japanese are redrawn
  (`tools/gfx.py`, `gfx/text.json`, previews in `gfx/out/`). `tools/build.py` already puts scripts, EXE strings and
  pictures on the disc: `build/seirei_en.cue` passes the smoke boot.
- **Seen in the game** (warps `prologue`, `intro_3`, `talk_2`, `battle_skill`, `credits`): NA1's five paragraphs, a
  chapter card, dialogue, the battle command menu, the last ending paragraph, STAFF and the first credits page.
- **Next:** phase 7. `python -X utf8 tools/check.py` runs tests, dump hash, lint and picture check. Still to add:
  `romdiff.py` (or a file-level compare: only the files of `build.edits()` may differ from the original disc) and a
  one-command check for `docs/status.json`. Clear what is open in `docs/polish.md`. A text change makes its
  chapter's story verdict stale: `python -X utf8 tools/review.py story` re-runs only those (about 2 minutes). The
  chapters include the narration and the chapter cards (ids `NA1-1`, `TITLE09`: edit those in `gfx/text.json`), and the
  phase-6 check compares them with the script as it is now, so it fails until the pass is renewed. The newest story
  passes repeat some findings already in `docs/polish.md` (same id twice): settle each id once.
- **Phase 6 reviews (2026-12-28, two rounds):** every finding is fixed. 魔 is "demonic", never "evil" (D14). The story
  chapters leave out a repeated string only while its Japanese, English and speaker equal the reviewed original
  (`is_repeat` in `tools/batches.py`), so an edit to one copy alone makes its chapter stale. `VISUAL-01bf4` is Shura's.
  Battle messages say "experience", not "EXP" (D15; seen in the game).
- **Not seen in the game yet (phase 8):** the 21 attack plates in a fight, NA2, the first two ending paragraphs, credits
  pages NO01-NO08 (`credits` needs about 25,000 frames), the chapter cards other than 3 and 9, NA1's paragraphs 2-5
  since their rewording.
- **Warp notes:** the scenes run at about real time on the interpreter; the whole list takes 20-40 minutes with 6 jobs
  on a shared machine. States land in `work/states/scenes/` (gitignored); from them the skill's `emu.py` works without
  `--debugger` and is much faster. Those there now are of the original disc: remake them on the English build.
- **Not reached by the debug tool:** save overwrite / format prompts and load errors (CAMP messages; they need memory
  card contents, for phase 8 stress saves), battle messages that need a real fight (skill use, MISS, enemy turns),
  the battle menus of later party members. `view.py` covers script files only, not the strings inside the EXEs.
- **Open bugs:** none in the game. PCSX-Redux's recompiler crashes in the opening movie (`docs/skill-gotchas.md`).
- **Waiting on the user:** nothing that stops the work.
  - Credits: the kanji names of staff and minor cast have no printed reading, so some romanizations are guesses, the
    least sure being Gaten Kurauchi (蔵内我天), Hiroshi Fujioka (藤岡央), Hideaki Maetomo (前塘英昭) and the company
    Samtack (サムタック). Corrections go in `gfx/text.json`.
  - The memory card save title is only "Princess of Darkness": the full title doesn't fit (D11).
  - Keyboard input in the emulator's window isn't checked by hand (scripted input works). To test, open
    `tools/pcsx/pcsx-redux.exe`, turn off Dynarec in the CPU settings, and load a disc.
