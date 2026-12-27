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
| 0x80010008 | camp flag: `CAMP` runs when >= 2 (verified) |
| 0x80010140 | 5 words, one per element spirit; at 16 the matching element event plays after stage 13 |
| 0x80011000 | what a program answers to the boot program, then 5 party bytes for the after-battle talk |

The new-game values are copied from 0x80018CD0 (0x1AC bytes, inside SLPS).

## VISUAL.EXE arguments (verified)

`\BIN\VISUAL.EXE;1 number kind b0 b1 b2 b3 b4`; the file name is built at 0x8002FE0C, and the path string is at
`sp+0x18` at 0x8002FF24, just after the script has loaded at 0x80101000.

- number 0: `PROLOGUE.MSG`; 1-13: `STAGE_n/STAGEnA` (kind 0) or `B` (kind 1); 30-34: `ELEMENT/PRIM, SHURA, MARM,
  SILUC, GAIA _A`; 21 would be `ENDING.MSG`, which is not on the disc.
- kind 2: the after-battle talk (何て言おう), whose strings are inside the EXE; b0-b4 say who is in the party.

## Warp scenes

`tools/debug/scenes.tsv`: `opening`, `title`, `prologue`, `intro_1-13`, `after_1-13`, `battle_1-13`, `camp_1-13`,
`element_*`, `talk_1-5`. Every one is a cold boot; `tools/debug/warp.lua` says what each writes.
