# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (not started). Phases 0 through 8 passed 2026-12-28.
- **Done:** all 1,807 entries of `script/` are English and lint clean; codex line and story reviews done; all 27
  pictures redrawn; `docs/polish.md` fully ticked; the whole game toured on the built disc beside the original.
- **Phase 8 result** (`tools/phase8_check.py`, about 6 minutes when the tours are current): smoke; 64 story runs and 348
  menu, battle and talk runs over both discs; 289 contact sheets, each with a codex `ok`; 1,806 of 1,807 strings seen
  drawn by the game (the other is the memory card save title, `docs/text_unshown.tsv`); narration, chapter cards and
  plates measured on the original's centre lines.
- **Bugs phase 8 found and fixed** (details: `docs/re/latin.md`): a blank row after every voiced line, which pushed the
  last row out of the window; pages wiped by `[cls]` that never waited for a button; message windows standing left of
  the centre; uneven columns in the level-up block. The debug warp set an impossible party size (over 7), which crashed
  the camp on both discs.
- **Next:** phase 9. `tools/release.py` from the skill's `assets/release.py`, the README, 4 page screenshots in
  `docs/screenshots/`, `jp_left.py`, `patchaudit.py`, agent playtesters over every chapter
  (`references/emulator-qa.md` §Agent playtest). The run ends at a built and verified zip: no `gh release create`, no
  change of the repo's visibility.
- **After any change:** rebuild, then `tools/phase8_check.py`. It replays only runs whose inputs changed, and names the
  sheets that need a new verdict: `qa_gate.py todo`, then `vqa.py codex` with `docs/visual-qa-brief.md`. A text change
  also makes its story chapter's verdict stale (`tools/review.py story`). Don't rebuild while a tour runs.
- **Patch changes:** a change in `tools/latin.asm` that covers new code needs new `HOOK_SHA1` values in `tools/latin.py`.
- **Review rules so far:** change text for Critical and Important findings; waive late Minor ones in `docs/polish.md`
  with the reason. 魔 is "demonic", never "evil" (D14); battle messages say "experience" (D15). The story chapters leave
  out a repeated string only while its Japanese, English and speaker equal the reviewed original (`is_repeat` in
  `tools/batches.py`). `VISUAL-01bf4` is Shura's. Narration and chapter cards (`NA1-1`, `TITLE09`) are edited in
  `gfx/text.json`, then `tools/gfx.py`.
- **Open, Minor (from the phase 7 review):** the pre-commit check runs neither `boxes.py` nor the disc check; 73 story or
  reply entries end with a row of 1-5 characters, which lint doesn't flag and the visual review accepts.
- **Limits of the tour:** the messages for card errors that need broken hardware, and every after-battle line, are
  forced by RAM pokes. No one has played the game from start to end in English yet: that is phase 9's playtest.
- **Scene states:** of the original disc in `work/states/scenes/` (the phase 2 check), of the English build in
  `work/states/scenes_en/` (gitignored). From a state the skill's `emu.py` works without `--debugger`, about 5x faster.
  `view.py` covers script files only, not the strings inside the EXEs.
- **Open bugs:** none known in the game. PCSX-Redux's recompiler crashes in the opening movie (`docs/skill-gotchas.md`).
- **Waiting on the user:** nothing that stops the work.
  - Credits: the kanji names of staff and minor cast have no printed reading, so some romanizations are guesses, the
    least sure being Gaten Kurauchi (蔵内我天), Hiroshi Fujioka (藤岡央), Hideaki Maetomo (前塘英昭) and the company
    Samtack (サムタック). Corrections go in `gfx/text.json`.
  - The memory card save title is only "Princess of Darkness": the full title doesn't fit (D11).
  - Keyboard input in the emulator's window isn't checked by hand (scripted input works). To test, open
    `tools/pcsx/pcsx-redux.exe`, turn off Dynarec in the CPU settings, and load a disc.
