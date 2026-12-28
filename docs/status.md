# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (done). Phases 0 through 9 passed 2026-12-28. v1.0 published the same day, repository
  public: https://github.com/mtlgames/seirei-shoukan-princess-of-darkness-en/releases/tag/v1.0
- **Cleaned after the release** (the skill's `clean.py`): `build/`, `work/disc/`, `work/playtest/`, most QA frames, and
  pcsx, armips and xdelta3 in `tools/` are deleted. Before the next build, refetch those three with `fetch_emu.py`
  (`AGENTS.md` §Paths has the versions), then `python -X utf8 tools/build.py --split`. Kept: `rom/`, `release/`,
  `work/states/`, the QA verdicts and their sheets, the playtest reports (`work/review/playtest/`).
- **Release:** `release/Seirei_Shoukan_Princess_of_Darkness_EN_v1.0.zip` (xdelta for Track 1 and the README), made by
  `python -X utf8 tools/release.py --version 1.0 --force` (all gates, about 10 minutes). Track 2 and the `.cue` of the
  dump stay as they are; `build/release/` holds that layout, playable.
- **Phase 9 result:** seven agent playtesters played every chapter and the ending: no blockers, no Japanese, no
  overflow. Fixed from it (`docs/bugs.md`): 78 wrong speaker tags and the lines written in the wrong voice, one blank row,
  a few stiff or garbled lines. All 289 contact sheets have a current `ok`.
- **After any change:** `tools/phase8_check.py`, then for sheets that need a verdict `qa_gate.py todo` and `vqa.py codex`
  with `docs/visual-qa-brief.md`. A text change also makes its story chapter's verdict stale (`tools/review.py story`).
  Don't rebuild while a tour or playtester runs. Then the release command.
- **Patch changes:** a change in `tools/latin.asm` that covers new code needs new `HOOK_SHA1` values in `tools/latin.py`.
- **Review rules so far:** change text for Critical and Important findings; waive late Minor ones in `docs/polish.md`
  with the reason. 魔 is "demonic", never "evil" (D14); battle messages say "experience" (D15). The story chapters leave
  out a repeated string only while its Japanese, English and speaker equal the reviewed original (`is_repeat` in
  `tools/batches.py`). `VISUAL-01bf4` is Shura's. Narration and chapter cards (`NA1-1`, `TITLE09`) are edited in
  `gfx/text.json`, then `tools/gfx.py`.
- **Speakers:** `speaker` in `script/msg` follows the portrait command (`FCxx`/`Cxx`: 00 Prim, 10 Shura, 20 Marm, 30
  Silk, 40 Gaia, 50 Fitt, 60 Rena), except where one window holds two speakers and the speech style says otherwise.
- **Open, Minor:** the pre-commit check runs neither `boxes.py` nor the disc check; some story entries end with a short
  last row, which the visual review accepts.
- **Limits of the testing:** the messages for card errors that need broken hardware, and every after-battle line, are
  forced by RAM pokes. The playtesters started most chapters from warped states, so chapter-to-chapter transitions were
  played only once (stage 2 into stage 3). No person has played the game from start to end in English.
- **Scene states:** of the original disc in `work/states/scenes/` (the phase 2 check), of the English build in
  `work/states/scenes_en/` (gitignored; remake after a text change). From a state the skill's `emu.py` works without
  `--debugger`, about 5x faster. `view.py` covers script files only, not the strings inside the EXEs.
- **Open bugs:** none known in the game. PCSX-Redux's recompiler crashes in the opening movie (`docs/skill-gotchas.md`).
- **Waiting on the user:** nothing that stops the work.
  - Credits: the kanji names of staff and minor cast have no printed reading, so some romanizations are guesses, the
    least sure being Gaten Kurauchi (蔵内我天), Hiroshi Fujioka (藤岡央), Hideaki Maetomo (前塘英昭) and the company
    Samtack (サムタック). Corrections go in `gfx/text.json`.
  - The memory card save title is only "Princess of Darkness": the full title doesn't fit (D11).
  - Not tried on real hardware or in DuckStation; keyboard input in the emulator's window isn't checked by hand. To test,
    open `tools/pcsx/pcsx-redux.exe`, turn off Dynarec in the CPU settings, and load `build/release/*.cue`.
