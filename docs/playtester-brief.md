# Playtester brief - Seirei Shoukan: Princess of Darkness

You play the translated build turn by turn and report what a player would trip over. Play only: no edits to the repo,
no git, no subagents, no build. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool; then return the whole report as your final message.

## Inputs (in your dispatch)
- Repo root `C:/Users/nathan/Documents/translation/seirei-shoukan-princess-of-darkness-en`: run everything from there.
- ROM under test: `build/seirei_en.cue`. A session dir of your own, start states, a goal, a turn budget.
- Start states of this build: `work/states/scenes_en/` (one per scene: `intro_N` story before stage N's battle,
  `battle_N`, `after_N` story after it, `camp_N`, `talk_1..5`, `element_<name>` spirit talk, `battle_clear`, ...).
  `ls` the folder once for the exact file names.
- `glossary.md` for names. Long files: read in parts with offset/limit.

## The loop
Always call play.py through `tools/emu_run.py` (the game crashes PCSX-Redux's recompiler):
```
python -X utf8 tools/emu_run.py play.py SESSION --rom build/seirei_en.cue --state work/states/scenes_en/<file>   # once
python -X utf8 tools/emu_run.py play.py SESSION circle --wait 90
python -X utf8 tools/emu_run.py play.py SESSION circle circle circle circle --gap 200 --every 100               # story
python -X utf8 tools/emu_run.py play.py SESSION --back 1
```
Without `--state` it boots cold. One session dir per start state (`SESSION/intro_3`, `SESSION/camp_3`, ...).
Each call prints PNG paths. Read them, then decide the next press. Never read a PNG in the same batch of tool calls as
the command that makes it. Never pipe the command; check its exit code.

## Controls
- circle confirms and turns a page; cross backs out; up/down/left/right move the cursor. Start skips the opening movie.
- Battle: a cursor on the map; choose a unit, then icons left to right: move, attack, special, items, end turn
  (shield), protect (heart), retreat. Camp: a vertical menu (equip, items, save, load, start).
- Story pages: the voiced lines may advance by themselves. Keep `--every` small enough that every page is in some shot.

## Watch for (each shot)
- Japanese left on screen (the game's Japanese logo and SHOEISHA stay on purpose); garbage or missing glyphs; text
  clipped by or spilling out of its box; a word cut mid-word; a page ending mid-sentence and losing text; an empty
  window where text belongs; uneven or off-centre text.
- English that reads wrong: typos, a name that differs from the glossary, the wrong speaker's voice, a menu label that
  doesn't say what the option does, a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing. Before calling something a freeze, wait
  (`--wait 600`): disc loads and long voice waits are normal.
- Tactics battles take long: play a turn or two per battle (move, attack, special, items, end turn), don't grind.
- If you suspect the original game does the same, say so: the controller checks on the Japanese disc.

## Report
### Route
What you reached and read, per start state, with step numbers.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown` (prefix the screen with the session name).
Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage, wrong name), wording (reads badly).
Write "none" if you found nothing.
### Notes
Controls and screens learned, for the next playtester.
