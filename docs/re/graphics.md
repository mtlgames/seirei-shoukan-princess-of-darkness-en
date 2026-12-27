# Graphics text survey

All pictures are PS1 TIM files under `work/disc/tree/`, uncompressed. `python -X utf8 tools/tim.py sheets` draws
them (308 distinct, 35 sheets in `work/gfx/sheets/`, palette 0). Readings below come from downscaled sheets:
check each against the full-size picture before redrawing (phase 6). No TIM inside an EXE carries text (the one
embedded in `CAMP.EXE` at 0x1240 is a 16x48 icon).

## To redraw in English (D5)

| File | Text | What |
|---|---|---|
| `BATTLE/NAME.TIM` | 飛燕・燕返し, 破邪・流星斬, 封魔・神聖剣 / レーザー・ファイバー, スター・ゲイザー, プリム・ア・レイ / スパーク・ブレイズ, バルカイノ・リターン, シュラ・ブレイク・ナックル / マーメイド・キュアー, アクア・リザレクション, マーム・ホーリー・レイン / バイオレント・ウインド, ブリザード・ウエイブ, シルク・スティル・ボウ / ストーン・フォール, アース・クエイク, ガイア・サーティ・ムーン / 破魔封印, 聖霊解放, 天神降臨 | 21 attack and spell name plates |
| `VISUAL/TITLE/TITLE01-13.TIM` | 第1話 光の精霊, 第2話 契約, 第3話 火と水と, 第4話 いいひと, 第5話 五大精霊, 第6話 因縁, 第7話 妖精の森, 第8話 魔王, 第9話 兄妹再会, 第10話 覚醒, 第11話 絆, 第12話 結束, 第13話 最終決戦 | chapter title cards |
| `VISUAL/NA/NA1.TIM`, `NA2.TIM` | narration pages of the prologue | full-screen text |
| `VISUAL/NA/ENDING.TIM` | ending narration | full-screen text |
| `VISUAL/STAFF/NO00-NO08.TIM` | staff and cast roll | credits in English (D3) |
| `VISUAL/STAFF/STAFF.TIM` | 精霊召喚 STAFF | heading (logo art stays, see below) |

All redrawn 2026-12-28: `tools/gfx.py` draws `gfx/text.json` onto the disc's own TIMs, `gfx/out/` shows the results,
`build.edits()` puts them on the disc. Same size, VRAM place and CLUT count as the originals. **Verified** in the
game from cold boots: all of them, by the phase 8 tours (`tools/tour.py`: 13 chapter cards, 13 narration and ending
pages, STAFF, NO00-NO08; `tools/menus.py plate`: the 21 plates, each in a real fight). `tools/centred.py` measures that
narration, cards and plates stand on the original's centre lines.

- Narration: PROLOGUE.MSG and STAGE13B.MSG show one paragraph at a time, `ISPRITE (layer, clut)-(clut x, y)-(screen x, y)
  -(width, height)-(source x, y)-...`. The English takes other rows, so `gfx.show()` rewrites height and source y.
- Credits: each page is one 256x256 sprite at x 30, y 40-60 on a 240-line screen: rows after 178 are never seen.
  NO02's moon and paw print (its corner, CLUTs 481 and 482) are sprites of their own at page rows 22 and 111, beside
  Nakajima's and Chiba's names, so those two names keep their rows.
- Chapter cards: the clean parchment is the median of the 13 cards with the shared heading painted over. The logo
  covers the card's first rows, so the heading stays at the Japanese one's height.

## Stays as it is

| File | Text | Why |
|---|---|---|
| `FIELD/TITLE.TIM`, `VISUAL/SYS/FRAME.TIM`, `FRAME2.TIM`, opening movie `XA/OPENING.STR` | the 精霊召喚 / プリンセス オブ ダークネス logo | D5: the Japanese logo stays, there is no official English version. `TITLE.TIM`'s PRESS START, NEW GAME, CONTINUE and (c) line are already English |
| `FIELD/CAMP.TIM`, `FIELD/END.TIM`, `VISUAL/SYS/LOAD.TIM`, `BATTLE/FONT1.TIM`, `VISUAL/STAFF/SE.TIM` | CAMP, STAGE CLEAR / FAILED / GAME OVER, NOW LOADING..., digits and MISS, SHOEISHA | already English |
| opening movie | Sword, Frame, Holy, Breeze, Magic, Darkness | already English |

## Developer notes, probably never drawn (guess; watch for them in the phase-8 tours)

`BATTLE/EFFECT/EFFECT16.TIM`, `EFFECT17.TIM` (handwritten scribbles beside sprites), `FIELD/ICON.TIM` (力のブローチは
鬼の角です。ごめんなさい。 below the icons), `VISUAL/ELEMENT/FACE00.TIM`, `FACE01.TIM` (placeholder cells: ゲルグ,
ミュウ, 少女1-5, 貴族1-5), `FIELD/FACE.TIM` (unreadable lettering in one burst).

## Fonts drawn from graphics

`FIELD/FONT.TIM`: ASCII and half-width katakana. It draws the unit names (half-width kana strings in `MAIN.EXE`
0x56C20-0x56D00 and `CAMP.EXE` 0x22670-0x22690: ﾌｨｯﾄ, ﾚﾅ, ﾌﾟﾘﾑ, the enemies), so those translate to ASCII with no
new font (verified on the camp and battle status screens, see the name rows of `docs/boxes.tsv`).

## Not text

Battle and field backgrounds, field map tile atlases (`FIELD/BG`), character and monster sprites, effects.
Not checked: every palette of the multi-palette effect sheets.
