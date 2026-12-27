"""The QA tours' own logic: which shots a script needs, and what counts as proof that a text was shown."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
try:
    import cover
    import extract
    import latin
    import menus
    import tour
except SystemExit:
    pytest.skip("skill not installed", allow_module_level=True)


@pytest.fixture
def one_script(monkeypatch):
    """tour.passing on a script of one entry whose built text is given."""
    def shots(text):
        monkeypatch.setattr(tour.layout, "final", lambda e: text)
        monkeypatch.setattr(tour.extract, "load", lambda path: [{"id": "X-1"}])
        data = b"LOAD\r\n" + latin.encode(text) + b"\r\nend"
        monkeypatch.setattr(tour, "disc_file", lambda rom, disc: data)
        return {name: data[6:at] for at, name in tour.passing("p", "d").items()}
    return shots


def test_a_message_that_fits_needs_no_shot_in_passing(one_script):
    assert one_script("One[n]two[n]three.[W3][WK]") == {}
    assert one_script("One.[WK][cls]") == {}


def test_rows_that_scroll_away_are_shot_with_a_row_of_overlap(one_script):
    shots = one_script("One[n]two[n]three[n]four[n]five[n]six.[WK]")
    assert shots == {"X-1_part1": latin.encode("One[n]two[n]three"),
                     "X-1_part2": latin.encode("One[n]two[n]three[n]four[n]five")}


def test_a_wiped_page_and_a_message_without_a_button_are_shot(one_script):
    assert one_script("One.[W9][cls][n]Two.[WK]") == {"X-1_part1": latin.encode("One.[W9]")}
    assert one_script("Prim![W9]") == {"X-1": latin.encode("Prim![W9]")}


@pytest.mark.parametrize("entry, drawn, shown", [
    ("%d: No data\n", "Save to which file?\n\n1: No data\n2: No data\n", True),
    ("%d: Chapter %-2s  Fitt  Lv%-2d\n", "Which?\n\n1: Chapter 13  Fitt  Lv99\n2: No data\n", True),
    ("Got %s!\n", "Gained 999 experience!\nGot Pearl Ring!\n", True),
    ("Right... Sorry, Master.", "Right... Sorry, Mas", False),
    ("Sorry, Master.", "Right... Sorry, Master.", False),
    ("%d: Damaged data\n", "1: No data\n", False),
])
def test_a_text_counts_only_as_whole_lines(entry, drawn, shown):
    assert bool(cover.pattern(entry).search(drawn)) == shown


def test_every_screen_text_has_a_case_that_can_show_it():
    """All 22 spoils and rewards, 7 characters x 3 plates, 5 spirits x 15 lines, 12 choices, every message."""
    table = menus.cases()
    assert sum(n.startswith("plate") for n in table) == 21
    assert {c.blob[2] for c in table.values() if c.blob} == set(range(12))
    assert {(c.blob[0], c.blob[1]) for c in table.values() if c.blob} == {(s, n) for s in range(5) for n in range(10)}
    names = {e["id"] for e in extract.load(extract.SCRIPT / "exe/MAIN.json") if e["off"] >= menus.NAMES["MAIN"]}
    assert {c.name for c in table.values() if c.name} == names
    for c in table.values():
        files = [menus.file_name(label) for _, label in c.shots]
        assert len(files) == len(set(files))
