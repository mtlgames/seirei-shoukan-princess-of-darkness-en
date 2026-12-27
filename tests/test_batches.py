"""tools/layout.py and this game's part of tools/batches.py: wrapping, voice waits, and that the lint can fail."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import latin
import layout
import phase6_check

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


def test_enemy_names_are_checked_against_the_glossary():
    entries, terms = batches.index(), batches.glossary()
    known = {j for jps, _, _ in terms for j in jps}
    names = [e for e in entries.values() if batches.marker.group(e) == "battle-name"]
    assert names and all(e["jp"] in known for e in names)
    eil = entries["MAIN-56c24"]
    assert batches.problems(eil, "Eil", terms) == []
    assert batches.problems(eil, "Eli", terms) == ["glossary: ｴｲﾙ -> Eil"]


def test_spoils_lines_are_measured_with_the_widest_item():
    names = [e["en"] for e in batches.index().values() if batches.marker.group(e) == "spoils"]
    widest = max(map(latin.pixels, names))
    assert latin.pixels(batches.widest()["reward"]) == latin.pixels(batches.widest()["result"]) == widest


def test_an_edit_after_the_story_pass_makes_its_chapter_stale(tmp_path, monkeypatch):
    script = tmp_path / "script"
    shutil.copytree(batches.SCRIPT, script)
    monkeypatch.setattr(batches, "SCRIPT", script)
    chapters = tmp_path / "chapters"
    assert batches.chapters(batches.ROOT / "docs/synopsis.md", chapters) == 0
    rows = [f"{p.stem}\t{p}\t{hashlib.sha1(p.read_bytes()).hexdigest()}\t0" for p in sorted(chapters.glob("*.txt"))]
    manifest = tmp_path / "manifest.tsv"
    manifest.write_text("\n".join(rows) + "\n", "utf8")
    assert phase6_check.stale_chapters(manifest) == []

    path = script / "msg/PROLOGUE.json"
    doc = json.loads(path.read_text("utf8"))
    entry = next(e for e in doc if e["id"] == "PROLOGUE-001")
    entry["en"] = "You have no heir!"
    assert batches.problems(entry, entry["en"], batches.glossary()) == []  # valid and fitting: only the pass is old
    batches.write_doc(path, doc)
    assert phase6_check.stale_chapters(manifest) == ["01_prologue"]

    manifest.write_text("\n".join(rows[:-1]) + "\n", "utf8")  # a chapter the pass never saw
    assert phase6_check.stale_chapters(manifest) == ["01_prologue", rows[-1].split("\t")[0]]
