# Translator brief - Seirei Shoukan: Princess of Darkness (PS1, 1998)

You translate part of the Japanese script of Seirei Shoukan: Princess of Darkness into English for a fan patch. It is a
voiced fantasy strategy RPG: Fitt, a 15-year-old prince raised in hiding, gathers five spirit girls to face the Demon King.
Warm and comic between battles, serious at the turns of the story.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table and rulings in `glossary.md`).
3. `docs/synopsis.md` - plot, who is who and the late reveals. Don't give a reveal away early; keep early lines
   consistent with what comes later.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>group<TAB>limit<TAB>Japanese`. The group is a row of `docs/boxes.tsv` (`story` is voiced dialogue,
the others are menus, items, names and the after-battle talk). `[n]` is a line break of the original: read the entry as
one utterance. Lines are in story order: use neighbours for context. Some lines are fragments of one sentence: make the
pieces read in sequence. The disc doesn't name speakers, so they were assigned by reading: report one that looks wrong.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`.

- Write `story` and `reply` lines as plain prose. The build wraps them and puts the voice waits (`[W0]`-`[W9]`, `[WK]`)
  back, so never write a wait code, and write `[n]` only where a break must fall.
- Keep `[cls]` where the Japanese has it in the middle of an entry: it clears the window. One at the end is added for you.
- In every other group keep the Japanese rows: one `[n]` for each of its `[n]`, a final one too.
- Copy every other `[...]` code and every `%d` or `%s`, in the same order. Never glue an ending onto a number ("%dth").

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line, laid out as the game shows it: `python -X utf8 tools/batches.py fit "English text" --id <id>`.

## Style
- Faithful: keep the information; adapt idiom, not meaning; add nothing, skip nothing. The Japanese voice clip plays
  with the line, so keep the order of its ideas. Adapt wordplay so the joke still lands (no translator notes).
- A story line has 3 rows of about 32 letters, about 90 in all; the ending scenes may run longer (see the limit column).
- Keep the speaker audible: each row of the style reference names the English devices for that voice. A line any speaker
  could have said is a mistake.
- Use names and terms exactly as in the glossary. Never abbreviate to fit. If a line can't fit without losing meaning,
  keep the meaning and report it as `LONG: id`.
- Honorifics are kept on names (Gelg-sama), not on titles ("the Demon King"). Western name order. Punctuation:
  「」 -> "...", ・・・ -> `...`, ！？ -> `!?`, 『』 -> nothing around a name, "..." around quoted words.

Mistakes found in earlier reviews:
- 魔 is the demonic force that balances the holy (聖), not moral evil. "Evil" is for 悪 and 邪悪 only; 妖気 is a "demonic aura".
- A name the Japanese says aloud was dropped ("..., can't you, Silk?"). Keep it: the player hears it.
- Fitt's "real father" is the king; the man who raised him is "Dad".

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
