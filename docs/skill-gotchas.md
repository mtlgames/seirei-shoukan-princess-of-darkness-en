# Gotchas for the skill

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md` / Text. VISUAL copied the previous page with sprintf(dst, src). A literal percent in the ASCII test stopped the line at the dollar sign. Replace these plain copies too, keeping the actual format calls.
- `references/platform-ps1.md` / EXE. On Windows with Python 3.14, Unicorn's initial mem_map can trigger pytest's fault handler even when emulation completes and returns to the exact expected PC. Suspend faulthandler just for that mapping.
- `references/pipeline.md` / Width gate. Prefix the header of both input TSVs with #. boxes.py treats a bare header as a real group, and skips width checks for px rows, so run the project's pixel check alongside it.

- `assets/batches.py` `kind()`: "・" falls in its katakana range, so `has_term` never finds a katakana name before "・・・" and the glossary check skips it silently. Fixed in `tools/batches.py` here (2 dropped names found); the skill's copy still has it.
- `references/translation.md` §Story pass: `qa_gate.py todo` leaves out chapters whose verdict is `issue`, so a re-run before the fixes land reviews nothing and exits 0. Check that the chapter files changed.
- `references/platform-ps1.md` §Emulator / `emu.py`: PCSX-Redux's dynarec (QA forks qa-2 and qa-3, with and without `-headless`) crashes with 0xC0000005 or 0xC0000374 in this game's opening movie on the original disc; `-interpreter` plays it. `emu.py --debugger` doesn't help on the fork, because it still passes `-dynarec` there: `emu.py` could use an `--interpreter` switch. Workaround: `tools/emu_run.py`.
- `references/emulator-qa.md` §Debug tool: `scene_states.py` starts `emu.py` as a child process, so a wrapper that patches the emulator command (our interpreter swap) has to rewrite that child command too.
- `references/platform-ps1.md` §Emulator: with `emu.py --debugger` and the interpreter, `L.on_exec` works from the first boot frame and writes to registers and code take effect (a cold-boot warp needs no savestate).
- `references/platform-ps1.md` §Disc rebuild: a dump split into two .bin tracks (data + CD audio) needs no special care: `dumpsxiso` on the .cue writes the audio as TRACK-02.WAV and `mkpsxiso` packs one .bin equal to the two tracks joined.
- `references/translation.md` §Story pass: `qa_gate.py check` hashes the chapter files saved at the last pass, so a script edit made afterwards still passes. The phase check has to make the chapters anew and compare them with the manifest (`tools/phase6_check.py` here). Put narration and title cards drawn as pictures into the chapters too, or no story reviewer reads them.
- `references/translation.md` §Story pass: a project that shortens its chapters by leaving out every entry whose `dup` names another id (we did; the skill's `chapters()` doesn't) hides edits to copies the build encodes on their own (and a same-text line of another speaker). Leave a copy out only while its Japanese, English and speaker equal the reviewed original (`is_repeat` in `tools/batches.py` here).
- `references/translation.md` §Story pass: each re-run returns new Minor taste notes for chapters that only changed to fix the last ones, so fix-and-re-run never ends. Fix Critical and Important only after the first round or two, and waive late Minor notes in docs/polish.md with a reason.
