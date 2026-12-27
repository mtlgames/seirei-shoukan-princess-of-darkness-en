# Text: encoding, scripts, renderer

Addresses are RAM addresses for the dump in `rom.sha1` (PS-X EXE: RAM = file offset + load address - 0x800).
**verified** = seen in the bytes or the disassembly; **guess** = not yet proven in the emulator.

## Where the text is (verified by reading the files)

| Source | What | Size |
|---|---|---|
| `MSG/PROLOGUE.MSG`, `MSG/STAGE_1..13/STAGE*A/B.MSG`, `MSG/ELEMENT/*.MSG` | all story and event dialogue, inside plain-text scripts | 32 files, about 2,700 text lines, about 26,000 characters |
| `BIN/CAMP.EXE` 0x944-0x1540 (file offsets) | item names and effects, memory card messages, camp menu, prompts | about 45 strings |
| `BIN/CAMP.EXE` 0x2269c | `第%d話` (two copies) | 2 |
| `BIN/MAIN.EXE` 0xebc-0x17a2 | item names again, battle messages | about 70 strings |
| `BIN/MAIN.EXE` 0x56b48-0x56c10 | battle command menu (攻撃, 移動, 特殊技...) | about 18 |
| `BIN/VISUAL.EXE` 0xa74-0x3ba0 | after-battle talk: choices and replies (何て言おう？), mostly 0x40-byte records | about 100 strings |

| `BIN/MAIN.EXE` 0x56C20-0x56D00, `BIN/CAMP.EXE` 0x22670-0x22690 | unit names in half-width katakana (ﾌｨｯﾄ, ﾚﾅ, enemies) | 29 and 7 |

**How EXE strings are referenced** (verified with `disasm.py xref` on samples; all addresses absolute 32-bit):

- pointer words in data tables: item names (`CAMP` 0x944, `MAIN` 0xEBC/0x1000), battle menu (`MAIN` 0x56B94), unit
  names (`MAIN` 0x56C24, pointed to by many per-unit records);
- `lui` + `addiu` pairs in code: messages (`CAMP` 0xC0C), after-battle prompts (`VISUAL` 0x39F8);
- fixed records reached by index from a base: the after-battle talk (`VISUAL` 0xA74 has a `lui` pair, the records
  after it, e.g. 0xAB4 at +0x40, have no reference of their own), so each stays within its 0x40 bytes unless the
  indexing code is changed.

No Japanese text in `SLPS_012.71`, `OPENING.EXE`, `TITLE.EXE` (their scan hits are code bytes) or `REFER/*.TXT`
(voice clip ids and lengths).

**Completeness (verified, `python -X utf8 tools/extract.py check`):** in `CAMP`, `MAIN` and `VISUAL` every
zero-terminated Japanese string in the ranges of `tools/extract.py` (`RANGES`) is the target of a pointer word or a
`lui` pair, except the after-battle talk records; no kana run lies outside them except one code word (`VISUAL`
0x13B3E).

- `VISUAL` 0xA74-0x35F4: 99 talk records in fixed slots of 0x40 (choices and Fitt's lines) or 0x80 bytes (the five
  spirits' replies), indexed from 13 bases. A line can't outgrow its slot without a code patch.
- `CAMP` 0x1400: the memory card save title, 42 bytes of full-width text in a 44-byte slot (the card header takes
  64), copied by the `lui` pair at file 0x7610.
- Codes inside EXE strings: `~cRGB` colour, `\n`, `printf` conversions.

## script/ format

`python -X utf8 tools/extract.py dump` writes `script/msg/<SCRIPT>.json` and `script/exe/<EXE>.json` (1,524 messages
and 283 EXE strings), keeping the English already there.

- MSG entry: consecutive dialogue lines, cut after a line ending in `WK`; `line`/`count` are the script lines it
  replaces (0-based). `jp` joins them with `[n]`; `W0`-`W9`, `WK` and `cls` are written `[W6]`, `[WK]`, `[cls]`.
- EXE entry: `off` is the file offset, `room` the bytes up to the next data; `[n]` is byte 0x0A, `[~c832]` the colour
  code. `dup` names the first entry with the same Japanese.
- The `W` codes are waits timed to the Japanese voice clip, often mid-sentence.

Encoding: Shift-JIS everywhere (cp932 decodes every MSG file). No compression on any text file.

## MSG script format (verified: files, and the reader around 0x8002FF44-0x80030920 in VISUAL.EXE)

- CRLF lines. The script is loaded whole at 0x80101000 and read in place; `gp+0xC4` is the read pointer. No
  pointer tables and no offsets into the file, so a line can change length freely.
- A line starting with a byte >= 0x80 is dialogue. A line starting with A-Z is a command (jump table at
  0x8002370C): `LOAD`, `XA "PLAY" (0)-(n)` (voice clip n of the list in `REFER/*.TXT`), `cls`, `ISPRITE`, `BGM`...
- `W0`-`W9` and `WK` are commands that also occur inside a line or in front of its text (`W6マスター`): wait, and
  wait for a button. `sk` ends a command line; `cls` clears the window; `&&` starts the next line (guess).
- Text after `end` is a comment (the only ASCII sentences on the disc: "In my innocent..." and two more).
- The reader consumes dialogue two bytes at a time, counts them in `gp+0xB0`, starts a new line after 16, keeps
  3 lines and scrolls. The 3 line buffers are 0x20 bytes each at 0x80070E20.

**So English can't go in as is:** a line beginning with an ASCII letter is read as a command, lines are cut at
16 two-byte steps, and the buffers hold 32 bytes. Phase 5 patches the reader (a text marker or a different test,
wider buffers, width-based wrapping).

## Renderer (verified by disassembly; not yet hooked in the emulator)

- Glyphs come from the BIOS kanji font: `Krom2RawAdd` (B0:51), stubs at 0x800398F8 (VISUAL), 0x80038BE8 (MAIN),
  0x8002CB54 (CAMP). There is no game font for this text.
- VISUAL.EXE: 0x80038A58 draws one glyph (16x15, 1bpp) into the buffer at 0x800A4FA0 (0x2000 bytes: 256 glyphs).
  ASCII 0x20-0x7E is turned into its full-width Shift-JIS twin (0x8003D870, table near 0x8006BACC).
- The layout loop at 0x80039208-0x80039394 places each glyph at its own x, y: advance 16 (space 16, tab 64),
  line height 16, `\n` newline, `~p` makes lowercase advance 12. A variable-width font is a change to that advance
  plus our own glyphs in 0x80038A58. `~cRGB` sets the colour (`~c832`): this looks like Sony's KanjiFnt library
  (guess), which MAIN and CAMP carry too.
- The glyph positions live at 0x800AC268 (16 bytes a glyph); 0x80038B98 packs the glyph images 16 to a row into
  a texture.

## Free space

- Disc: files can grow; `mkpsxiso` lays the disc out again (LBA lookups in the EXEs: not checked yet).
- RAM: `VISUAL.EXE` has zero runs at file 0x4D3FD (4,204 bytes) and 0x4E774 (1,045); the other EXEs have runs of
  the same shape. These are candidates only: trap-fill them before putting code or a font there.
- MSG buffer: the largest script is 38,844 bytes at 0x80101000; what follows it in RAM is not mapped yet.
  English in one byte a letter should come out near the Japanese size.

## Other

- Voices: the story is voiced (`XA/*.XA`); the voices stay Japanese.
- Title screen and opening movie: see `graphics.md`.
