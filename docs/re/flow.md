# Program flow and the debug warp

RAM addresses, original disc. **verified** = driven by `tools/debug/warp.lua` in the emulator; the rest is read from
the disassembly.

## Programs (verified)

`SLPS_012.71` stays resident at 0x80012000 and runs one program at a time, each loaded at 0x80020000:
`OPENING`, `TITLE`, `VISUAL` (script reader), `CAMP`, `MAIN` (battle map). All launches go through 0x8001299C
(a0 = argc, a1 = argv); 0x80012A38 takes a whole command line and splits it.

The main function is 0x80012CF8: init, `OPENING`, `TITLE` (label 0x80012D40), then by the title's answer (first
byte at 0x80011000: 1 = new game, so prologue `VISUAL 0 0`; 2 = `CAMP continue`). The stage loop (0x80012DFC) runs
`CAMP` when the camp flag is >= 2, `VISUAL stage 0` when the skip flag is 0, then `MAIN`, then the after-battle
programs, and adds 1 to the stage.

## Shared data

| Address | What |
|---|---|
| 0x80010000 | stage number, 1-13 (verified) |
| 0x80010004 | 1 = the stage intro has played, go to the battle (verified) |
| 0x80010008 | party size, 1-7: `CAMP` runs when >= 2 (verified). Above 7 both discs crash once a camp menu lists the party |
| 0x8001000C | 7 party records of 0x2C bytes (Fitt, Prim, Shura, Marm, Silk, Gaia, Rena), words: level, experience, HP, MP, WT, STR, DEF, AGI, INT, LUK, equipment (verified on the camp's panel) |
| 0x80010154 | 10 words: how many of each ring and brooch; 0x8001017C: 12 words, how many of each item (verified) |
| 0x80010140 | 5 words, one per element spirit; at 16 the matching element event plays after stage 13 |
| 0x80011000 | what a program answers to the boot program, then 5 party bytes for the after-battle talk |

The new-game values are copied from 0x80018CD0 (0x1AC bytes, inside SLPS).

## VISUAL.EXE arguments (verified)

`\BIN\VISUAL.EXE;1 number kind b0 b1 b2 b3 b4`; the file name is built at 0x8002FE0C, and the path string is at
`sp+0x18` at 0x8002FF24, just after the script has loaded at 0x80101000.

- number 0: `PROLOGUE.MSG`; 1-13: `STAGE_n/STAGEnA` (kind 0) or `B` (kind 1); 30-34: `ELEMENT/PRIM, SHURA, MARM,
  SILUC, GAIA _A`; 21 would be `ENDING.MSG`, which is not on the disc.
- kind 2: the after-battle talk (何て言おう), whose strings are inside the EXE; b0-b4 say who is in the party.

## Script reader (VISUAL.EXE, verified)

gp = 0x8006E6F8. gp+0xC4: pointer into the script at 0x80101000; at a `WK` it stands just past the code until the
button. gp+0xB0: column count, gp+0xB4: row. A command between two lines of one window makes the reader fake a full
line (0x80030380), so that number has to follow the row length: 15 for the original's 16 columns, 63 for our 64.

## Battle (MAIN.EXE, verified)

- 0x8009B520: pointers to the unit records on the map, the active unit first. Record: +0 name pointer, +4 side, +8 kind
  (0-6 = the party in the order above), +0xC level, +0x10 experience, +0x14 HP, +0x18 MP, +0x20 / +0x24 their maxima,
  +0x48 / +0x4C map x / y. The party's templates start at 0x8006E8CC, 0x6C bytes each.
- 0x8002B994 (kind, x, y, string): message window; 0x80031408 (experience, count, items): reward window; 0x80031CBC:
  "is the battle won" check (1 = won, 2 = lost); 0x80024D04: skill name plate, 80x16 at (210,210), u = (level - 1) * 80,
  v = kind * 16 of `NAME.TIM`.
- CAMP.EXE's message window is 0x8002461C (kind, x, y, string).
- After-battle talk: choices at 0x80020274 (12 x 0x40), Fitt's lines at 0x80020574 (12 x 0x40), the spirits' at
  0x80020874 (5 x 15 x 0x80: 10 first lines, 5 answers). They are copied to the stack as the program starts, and the
  game picks from them at random.

## Memory card (verified)

One block, `BISLPS-01271`; three files of 0x200 bytes at 0x200, 0x400 and 0x600 of the block (0x2200 .. on the card): the
shared data from 0x80010000, and in the last word the sum of the bytes before it. A wrong sum shows as "Damaged data".

## QA tours

- `tools/tour.py` plays every script on both discs from a cold boot and shoots every page; `tools/menus.py` does
  everything outside the scripts, from savestates of a cold boot, with RAM pokes that choose the message, item, unit or
  skill. `tools/sheets.py` puts both discs side by side for the reviewers, `tools/cover.py` proves from the logs that
  each entry of `script/` was shown. `tools/phase8_check.py` runs all of it, skipping runs whose inputs did not change.

## Warp scenes

`tools/debug/scenes.tsv`: `opening`, `title`, `prologue`, `intro_1-13`, `after_1-13`, `battle_1-13`, `camp_1-13`,
`element_*`, `talk_1-5`. Every one is a cold boot; `tools/debug/warp.lua` says what each writes.
