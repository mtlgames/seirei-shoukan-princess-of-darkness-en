"""tools/layout.py and this game's part of tools/batches.py: wrapping, voice waits, and that the lint can fail."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import latin
import layout

LINE = {"id": "STAGE1A-900", "line": 1, "count": 1, "speaker": "Fitt", "jp": "[W3]レナ[W5]・・・[n][W4]行くぞ！[WK]"}


def rules(en, **kw):
    return batches.problems({**LINE, "en": en, **kw}, en, batches.glossary())


def test_waits_come_back_in_order_and_at_word_ends():
    text = layout.final({**LINE, "en": "Rena... Here I come!"})
    assert layout.WAIT.findall(text) == ["W3", "W5", "W4", "WK"]
    assert text.startswith("[W3]") and text.endswith("[WK]")
    assert latin.CONTROL.sub("", text) == "Rena... Here I come!"


def test_wrap_keeps_every_word_inside_the_window():
    text = "Those who swore the pact with the Five Great Spirits shall never again walk alone in the dark."
    rows = layout.wrap(text)
    assert " ".join(rows) == text and len(rows) > 1
    assert all(latin.pixels(r) <= layout.STORY for r in rows)


def test_window_clears_must_match_the_japanese():
    e = {**LINE, "jp": "レナ・・・[cls][n]行くぞ！[WK]"}
    assert "[cls][n]" in layout.final({**e, "en": "Rena...[cls]Here I come!"})
    with pytest.raises(ValueError):
        layout.final({**e, "en": "Rena... Here I come!"})


@pytest.mark.parametrize("en, words", [
    ("Rena... Here I come!", None),
    ("Lena... Here I come!", "glossary: レナ"),
    ("Rena...[WK] Here I come!", "a wait code"),
    ("Rena... 行くぞ!", "Japanese left"),
    ("Rena\N{HORIZONTAL ELLIPSIS} Here I come!", "unencodable"),
    ("Rena... " + "Here I come! " * 12, "rows, 3 fit"),
])
def test_lint(en, words):
    found = rules(en)
    assert found == [] if words is None else any(words in f for f in found)
