# Visual-QA reviewer brief - Seirei Shoukan: Princess of Darkness (PS1)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything except
your one verdict file: no edits to the repo, no git, no subagents. The controller starts the reviewers with the skill's
`vqa.py`; what follows from "Judge" on is their prompt.

## Judge
Every sheet has rows: **left half = the English build, right half = the original Japanese game** at the same moment. A
small label above each row names the message or screen. Judge the left half; the right half shows how it should look.

- `story/*`: the dialogue window, one row a message. The window shows three text rows and **scrolls**: the first one or
  two rows often are the end of the message before, as on the right. The new message is the last text in the window and
  must be complete: it ends with punctuation, and the text next to it in the original has nothing the English lacks.
  A message of more than three rows scrolls while it types, in the original too, so its last shot starts mid-sentence:
  then the rows above it on the sheet, labelled `<id>_part1`, `_part2`.., show its beginning (they can be on the sheet
  before). Those are shot while the text still types: there the lowest row may stop early or lack its last letter, and
  the right half is empty. Judge the rows above the lowest one.
- `pictures/*`: whole frames: narration, chapter cards, story art, credits.
- `menus/*`: whole frames: camp, shop-like lists, prompts, battle messages, status panels, skill name plates (the small
  blue plate at the lower right of a fight), after-battle talk. Values are test values (99 of everything, Lv99, any
  item with any amount): numbers are never an issue, how they fit is. A row whose label ends in "forced" shows a
  message on a screen where the game would not show it: judge only the message's own window. "choice, both rows forced"
  shows one answer on both rows, on both discs. `battle_name_*` puts every unit's name on one unit's panel, and `plate_*`
  makes one unit into each character: a name beside another character's portrait or figure is no issue there.

An `issue` is any of:
- Japanese still visible in the left half (the logo 精霊召喚 / プリンセス オブ ダークネス stays Japanese on purpose);
- text overflowing a box, clipped by a frame, or running off screen; a last row cut at the window's lower edge;
- a message that stops mid-sentence, a row that is missing, an empty text row between two text rows;
- text off-centre where the original centres it;
- garbage pixels, wrong or missing letters, text left over from another screen;
- a word split across rows;
- the cursor, a button sign or an icon covering a letter;
- the wrong text for the original beside it (another line, another item, another name);
- a name or term that differs from the glossary.

A defect that repeats across rows or sheets is an `issue` on every sheet it shows on. "Systematic", "minor" or "nit" is
never a reason for `ok`. Name the row's label in the note.

Never an issue (`ok`):
- wording and style (reviewed separately), as long as the meaning matches;
- a short last row of one or two words, ragged right edges, the English taking more or fewer rows than the Japanese;
- a slightly different animation frame, portrait blink, fade, scrolling background or cursor blink between the halves;
- a missing right half;
- the small fixed-width capitals (STR, DEF, AGI, INT, LUK, HP, MP, WT, Lv, Exp) of the status panels: original art;
- small signs in the art that are the same in both halves.

## Verdicts
`id<TAB>ok|issue<TAB>what and where`, one line per id: for an issue, which row, which text, what is wrong.
