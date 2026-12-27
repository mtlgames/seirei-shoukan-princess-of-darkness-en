# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (not started). Phases 0 through 7 passed 2026-12-28.
- **Done:** all 1,807 entries of `script/` are English and lint clean; codex line and story reviews done; all 27
  pictures redrawn; `docs/polish.md` fully ticked. `tools/discdiff.py` judges the built image against the original disc
  and `script/`: every entry's English, every EXE write logged (`build/writes/`, `tools/romdiff.py`), no reachable
  Japanese, 62 of 562 files changed. `tools/phase7_check.py` is the phase 7 check; both its reviews' Important findings
  are fixed (pictures: the built TIMs equal `gfx.py`'s bytes, palettes the original's outside the chapter cards). A patch change in `tools/latin.asm` that covers new code needs new `HOOK_SHA1` values in `tools/latin.py`.
- **Open from the phase 7 review (Minor):** the pre-commit check runs neither `boxes.py` nor the disc check; lint misses
  short last lines (73 story or reply entries end with 1-5 characters on their own row); `CAMP-00d14` and `CAMP-00eb8` use
  `%-2s` for the chapter number, against the unchanged-width rule in `docs/re/latin.md` (they fit; document it).
- **Seen in the game** (warps `prologue`, `intro_3`, `talk_2`, `battle_skill`, `credits`): NA1's five paragraphs, a
  chapter card, dialogue, the battle command menu, the last ending paragraph, STAFF and the first credits page.
- **Next:** phase 8. Set up `work/qa/manifest.tsv`, remake the scene states on the English build, tour every scene,
  and have the review agent (codex, `scripts/vqa.py`) write the verdicts.
- **Story pass:** a text change makes its chapter's verdict stale (`tools/review.py story`, about 2 minutes), and every
  pass returns new Minor wording notes. Change text for Critical and Important findings; waive late Minor ones in
  `docs/polish.md` with the reason. The chapters include the narration and chapter cards (ids `NA1-1`, `TITLE09`: edit
  those in `gfx/text.json`, then run `tools/gfx.py` so `gfx/out/` is current).
- **Review rules so far:** 魔 is "demonic", never "evil" (D14); battle messages say "experience" (D15). The story
  chapters leave out a repeated string only while its Japanese, English and speaker equal the reviewed original
  (`is_repeat` in `tools/batches.py`). `VISUAL-01bf4` is Shura's.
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
