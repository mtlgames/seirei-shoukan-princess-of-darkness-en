# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tbl/latin.txt` | Original pixel drawings for this project, 2026-12-28 | MIT, same as repo | yes | Dialogue, camp and battle windows | Packed by `tools/latin.py` into an advance and 11 one-byte rows per character |
| `fonts/Almendra-Bold.ttf` | github.com/google/fonts `ofl/almendra`, fetched 2026-12-28 | SIL OFL 1.1 (`fonts/Almendra-OFL.txt`) | yes, drawn into pictures | Chapter cards (`tools/gfx.py`) | none; its "1" looks like "I", so chapter numbers are words |
| `fonts/Tiny5.ttf` | github.com/google/fonts `ofl/tiny5` (variable font, default instance), fetched 2026-12-28 | SIL OFL 1.1 (`fonts/Tiny5-OFL.txt`) | yes, drawn into pictures | Attack name plates, 8px size drawn at double height | none |
