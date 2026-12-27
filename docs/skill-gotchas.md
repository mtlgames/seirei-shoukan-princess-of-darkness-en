# Gotchas for the skill

One line each: the reference file it belongs in, then the fact.

- `references/platform-ps1.md` §Emulator / `emu.py`: PCSX-Redux's dynarec (QA forks qa-2 and qa-3, with and without `-headless`) crashes with 0xC0000005 or 0xC0000374 in this game's opening movie on the original disc; `-interpreter` plays it. `emu.py --debugger` doesn't help on the fork, because it still passes `-dynarec` there: `emu.py` could use an `--interpreter` switch. Workaround: `tools/emu_run.py`.
- `references/platform-ps1.md` §Disc rebuild: a dump split into two .bin tracks (data + CD audio) needs no special care: `dumpsxiso` on the .cue writes the audio as TRACK-02.WAV and `mkpsxiso` packs one .bin equal to the two tracks joined.
