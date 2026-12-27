# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `text.md` | original text, script format, renderer, free space | read from files and disassembly |
| `latin.md` | English engine, marker build and width measurements | tested in PCSX-Redux, including a pixel comparison of all printable glyphs |
| `graphics.md` | pictures with text, what gets redrawn | surveyed from all TIMs and the opening movie |
| `flow.md` | which program runs when, shared data, the debug warp | driven in the emulator by `tools/debug/warp.lua` |
