# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tbl/latin.txt` | Original pixel drawings for this project, 2026-12-28 | MIT, same as repo | yes | Dialogue, camp and battle windows | Packed by `tools/latin.py` into an advance and 11 one-byte rows per character |
