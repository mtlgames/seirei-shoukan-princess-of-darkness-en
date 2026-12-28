# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 are the owner's standing answers for unattended runs.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-28 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the Japanese logo stays only if it has no official English version |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. No publishing, no change of repo visibility: the run ends at a verified release zip |
| D7 | 2026-12-28 | Review agent | claude, codex, opencode, antigravity | codex |
| D8 | 2026-12-28 | Existing saves, memory cards, savestates | - | None: build the debug tool as usual |
| D9 | 2026-12-28 | Name spellings | official, fan patch, Hepburn, natural spelling | No official or fan English spelling was found (web check), so names are natural spellings of the katakana, checked against the disc's own file names (`glossary.md`). Agent's default |
| D10 | 2026-12-28 | 魔王様 with D1's honorifics | Demon King-sama, Demon King | "Demon King": -sama stays on names only (Gelg-sama), not on a title. Agent's default |
| D11 | 2026-12-28 | Save title on the memory card | full title, subtitle only | Subtitle only, "Ｐｒｉｎｃｅｓｓ　ｏｆ　Ｄａｒｋｎｅｓｓ": the BIOS needs two-byte characters and the slot holds 21. The full title would take 37, over the 32 of the PS1 save header too |
| D12 | 2026-12-28 | People in the credits | Hepburn readings, keep kanji | Hepburn, Western order. Voice actors use their known readings; staff and minor cast whose reading isn't printed on the disc have the likeliest one. Nicknames as romaji (Satochi, Momii, Team Sabamiso) |
| D13 | 2026-12-28 | Attack plates (74px) | shorten, condensed font | Condensed font at double height; every name whole, except that a paired kanji name (飛燕・燕返し) is one English name |
| D14 | 2026-12-28 | 魔 in the narration and dialogue | evil, demonic, dark power | "Demonic" (once "our own power", Zazan speaking): 魔 is the force that balances 聖, and the script keeps it apart from 悪, moral evil. 妖気 is a "demonic aura". From the phase 6 review |
| D15 | 2026-12-28 | 経験値 in battle messages | EXP, experience | "experience" spelled out (D4): it fits both the windows and the strings' own bytes. The status panel's "Exp" is the original art. Agent's default, from the second phase 6 review |
| D16 | 2026-12-28 | Publish v1.0 | - | The user asked to publish, then clean up: repository made public, GitHub release v1.0. D6's "no publishing" still holds for later versions until the user asks |
