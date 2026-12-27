# English engine and width measurements

Run `python -X utf8 tools/marker.py check` from the repo root. It verifies the dump, creates
`build/marker.bin` and `.cue`, and checks `work/marker/text.tsv` against `docs/boxes.tsv` with both the
project's pixel check and the skill's `boxes.py`. The marker build uses the original Japanese entries as
templates and leaves the translation files alone. Use `build` instead of `check` to pack just the disc.
The regular build stays separate until insertion.

## What was measured

The 1,524 MSG entries have numeric keys. The EXE entries have two-letter keys. Search the TSV for a key
in brackets to find the script ID. Each template keeps its waits, variables, colour changes and line count.
The TSV shows visible text with variables expanded to stress values. The save title CAMP-01400 has a
full-width key in the disc image and a separate 42-byte check. It goes to the memory-card header via
0x80026e1c and has no in-game box.

The gate runs 16 cold boots on PCSX-Redux's interpreter, including the smoke route, the string viewer
and the measurement routes in `tools/debug/warp.lua`. The latter can supply a populated slot, increase
level and MP or substitute the real battle reward or notice window for the end-turn prompt. They do
not modify the image or require a save. Shots and logs are under `work/qa/shots/marker/<scene>/`.
The gate reuses them when the input files, routes and viewer match the previous tour. Delete
`work/marker/tour.sha256` to force a fresh tour. Pillow reads the frames for glyph and marker checks.

* For each variable-width group the gate finds a matching key in the proof frame and measures every
  exported English row. The two unit-name fields use FIELD/FONT.TIM and 8px ASCII cells. Checked by eye
  with odd-length names on both status screens. The widths in the TSV are safe budgets with margins,
  in pixels for px and cells for none. Several panels grow in 16px steps.
* VISUAL opens its window at 0x8002fce0 with x=65, y=176, width 240, height 48. See
  `ascii/f002000.png` for the bitmap check of every printable character, including a double space,
  on three rows. The first row advances 234px. Use **220px** for story lines so any row can scroll
  to the bottom and still clear the wait sprite at x289. The portrait is outside this area. The prologue
  and ending narration pictures are separate graphics, listed in `graphics.md`.
* The tour proves representative windows. It does not visit all script lines, actual card failures,
  every combat action, all character combinations or the graphics survey. Repeat visual QA with real text.

## Implementing the translation

* Use `latin.script(data, entries)` and `latin.overlay(name, data, entries)` with filled `en` fields.
  The marker builder shows the calls. `extract.rebuild` remains the original Shift-JIS roundtrip path.
  Use `marker.group(e)` for the window and `latin.pixels(s)` for one visible ASCII line. Preserve all
  waits in order, word-wrap with [n] before encoding, and check encoded bytes as well as pixels.
* In MSG, printable ASCII has bit 7 set. W0..W9, WK, cls and CRLF stay ordinary bytes. This makes a
  literal W or the word cls unambiguous. The hook at 0x80030044 consumes one text byte or the game's
  normal command pair. Three 64-byte rows replace the 32-byte rows. Each holds at most 62 printable
  bytes plus LF and NUL. The game scrolls when a fourth line starts. Whole-file build cap 40 KiB,
  a conservative ceiling tested with the marked prologue. The exact end of the arena is unknown.
* `tools/latin.asm` replaces the now-unused BIOS kanji conversion code in each overlay. The long zero
  runs mentioned in `text.md` have live references. The assembler runs with -erroronwarning. The
  95 glyphs in `tbl/latin.txt` pack to 12 bytes each including advance. VISUAL expands them for the
  existing glyph packer. MAIN and CAMP retain texture caching, use byte keys and measure even cache hits.
  Their menu draw and sizing routines share the same widths. They interpret ~cRGB as a colour.
* After a command between two lines (every voice line), the reader at 0x80030380 sets the column count so that the
  next text starts a new row. It must be one less than the row length: 63 for our 64. With the original's 15 the
  next message got a blank row, and its last row fell out of the window. Tested by running the reader in Unicorn
  (`tests/test_latin.py`).
* The message windows of CAMP (0x8002461C) and MAIN (0x8002B994) got an x set by hand for each Japanese text and a width
  in 16px cells. Our sizing routine also returns the exact width in v1 and the centred x in v0, and the window uses
  those, so a window fits its text and stands in the middle whatever the caller asks for. Rows inside a window stay
  left-aligned: a Yes/No row, `CAMP-00f50` (fixed panel) and the title in `MAIN-01638` are centred with leading spaces
  (4px each), so adjust those when the text around them changes.
* `layout.final()` puts the last wait of a page that a [cls] wipes behind its last word: there is no button there.
* EXE text is plain ASCII except the card title. Preserve printf conversions exactly, including widths
  (`CAMP-00d14` and `CAMP-00eb8` pad the chapter to two places, `%-2s`, so the columns line up: seen with "Chapter 13").
  For a literal percent in a format use %%. Unit-name and item pointers can move into the remaining
  conversion-code space. The build refuses relocation for code references and indexed records. Check
  every slot including the final NUL. In VISUAL the first 12 choice records need an eight-space indent
  for the cursor. They feed the two %s fields in VISUAL-03a10. VISUAL-039f8 is the separately typed
  introduction. The other talk records have a second typing loop, patched for odd byte counts.
* To inspect a built line, run `python -X utf8 tools/debug/view.py STAGE1B:34-40 --rom build/marker.cue`.
  Line numbers refer to the built MSG. Use `--raw "STAGE1B:First line[n]Second line"` for a custom box.
