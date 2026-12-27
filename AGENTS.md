# Seirei Shoukan: Princess of Darkness (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`; the skill directory is what `python tools/skill.py` prints). Read it before ROM, text or QA work. One-time after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`        -> build/seirei_en.bin + .cue, both tracks in one .bin (checks the dump against `rom.sha1` first; edits go in its `edits()`; `--identity`: byte-identical repack)
- Check:    `python -X utf8 tools/check.py`  (tests + lint, run side by side; the pre-commit hook runs this)
- Disc:     `python -X utf8 tools/discdiff.py` (after a build: only allowed writes); `tools/phase7_check.py` runs check, build and this
- Script:   `python -X utf8 tools/extract.py dump|check`  (writes `script/`, keeping the English; check: matches the disc, nothing missed)
- English:  written as plain prose in `script/` (`tools/layout.py` adds line breaks and voice waits at build). Change lines with `python -X utf8 tools/batches.py fix FILE --since none` (`id<TAB>English` rows; `--dry` checks only), then `lint`. Reviews by codex: `python -X utf8 tools/review.py lines|story [NN]`.
- Pictures: texts in `gfx/text.json`; `python -X utf8 tools/gfx.py` redraws `gfx/out/` (needs Pillow, numpy, opencv-python).
- Markers:  `python -X utf8 tools/marker.py check` builds `build/marker.cue`, tours it and checks widths. English engine, limits and proof shots in `docs/re/latin.md` and `docs/boxes.tsv`.
- QA tours: `python -X utf8 tools/tour.py [STAGE1B ..]` (every page of the scripts, both discs), `tools/menus.py [CASE ..]` (menus, battle, talk), then `tools/sheets.py` (contact sheets) and `tools/cover.py` (text coverage); all of it with the verdict gate: `tools/phase8_check.py`
- Smoke:    `python -X utf8 tools/emu_run.py build/seirei_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (ends on the title screen; original disc: `rom/Seirei Shoukan - Princess of Darkness (Japan).cue`)
- Warp (any scene from a cold boot, use it instead of asking the user for saves): `python -X utf8 tools/emu_run.py build/seirei_en.cue --out work/qa/warp --debugger --frames 1800 --script tools/debug/warp.lua --var "SCENE='battle_3'" --shot-every 200 --sheet`; scene names in `tools/debug/scenes.tsv`, states of all of them: the phase-2 check in `docs/status.json`
- String viewer: `python -X utf8 tools/debug/view.py STAGE1B:34-40 --rom build/seirei_en.cue` (script lines in the game's own box)
- Release:  `python -X utf8 tools/release.py --version 1.0 --force` -> `release/` zip with an xdelta for Track 1 (never publish without the user)
- Setup:    `python -X utf8 tools/doctor_check.py` (phase-0 check)

## Paths
- Original disc: `rom/Seirei Shoukan - Princess of Darkness (Japan).cue` + 2 `.bin` tracks (data, CD audio; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked copy: `work/disc/tree/` + `work/disc/layout.xml` (made by `tools/build.py` when missing; never edit it).
- Emulator: this repo's own PCSX-Redux in `tools/pcsx/` (release `qa-3`, https://github.com/mtlgames/pcsx-redux/releases/download/qa-3/pcsx-redux-qa-f22bab49-win64.zip; gitignored), BIOS `tools/bios/scph5500.bin`. Disc tools: `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). Refetch any with the skill's `fetch_emu.py`; versions in `tools/*/SOURCE.txt`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- **Cold boots need `tools/emu_run.py`** (the interpreter): PCSX-Redux's recompiler crashes in the opening movie, on the original disc too. From a savestate past the title, the skill's `emu.py` is stable so far and about 5x faster.
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- Independent reviews: the skill's `review_agent.py` / `vqa.py` with `codex` (D7).
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Slow commands: split independent parts and run them side by side; never drop a check to save time.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
