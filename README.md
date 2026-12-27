# Seirei Shoukan: Princess of Darkness English translation

Unofficial English fan translation of **Seirei Shoukan: Princess of Darkness** (PS1, Shoeisha, 1998): the source text
and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story, spirit conversations, after-battle talk | Translated |
| Menus, items, skills, battle and system messages | Translated |
| Title cards, narration, attack plates, staff credits | Redrawn in English |
| Game logo, publisher logo | Left as they are (there is no official English logo) |
| Voices and songs | Japanese; the story's voiced lines have their English on screen |
| Memory card save title | "Princess of Darkness" (the full title does not fit) |

Tested in PCSX-Redux, not on real hardware. Turn its recompiler (Dynarec) off: it crashes in the opening movie, on the
Japanese disc too. Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ with Pillow, numpy and opencv-python, and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/seirei-shoukan-princess-of-darkness-en
cd seirei-shoukan-princess-of-darkness-en
# copy your dump (.cue and both .bin tracks) to rom/, named "Seirei Shoukan - Princess of Darkness (Japan)..."
#   Track 1: 441096432 bytes, SHA-1 2e9bb4d2cfc17444ccdf65e88eaea288aae106c2
#   Track 2: 49620144 bytes, SHA-1 edb477aebf12a3e5df279cea1c449809b23fb2bc
#   (the build refuses any other dump, see rom.sha1)
# unpack mkpsxiso v2.30 (Windows) into tools/mkpsxiso/
python -X utf8 tools/build.py                          # -> build/seirei_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Shoeisha's and is included only so
the translation can be checked against it. Seirei Shoukan: Princess of Darkness is (c) 1998 Shoeisha; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
