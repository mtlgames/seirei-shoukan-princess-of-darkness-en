"""tools/build.py: the identity build (needs the dump and mkpsxiso), and that its comparison can fail."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import build


def test_identity_build():
    if not all(t.is_file() for t in build.TRACKS) or not (build.MKPSXISO / "mkpsxiso.exe").is_file():
        pytest.skip("no dump or no mkpsxiso")
    assert build.identity() == []


def test_split_is_a_patched_track_1_and_the_original_audio(tmp_path, monkeypatch):
    tracks = [tmp_path / "1.bin", tmp_path / "2.bin"]
    tracks[1].write_bytes(b"a" * 100)
    cue = tmp_path / "d.cue"
    cue.write_text("cue")
    monkeypatch.setattr(build, "TRACKS", tracks)
    monkeypatch.setattr(build, "CUE", cue)
    image, out = tmp_path / "image.bin", tmp_path / "release"
    image.write_bytes(b"d" * 250 + b"a" * 100)
    build.split(image, out)
    assert (out / "1.bin").read_bytes() == b"d" * 250
    assert build.split_problem(image, out) is None
    image.write_bytes(b"e" + b"d" * 249 + b"a" * 100)
    assert build.split_problem(image, out)
    image.write_bytes(b"d" * 251 + b"b" * 100)
    with pytest.raises(SystemExit):
        build.split(image, out)


def test_a_changed_byte_or_size_is_reported(tmp_path, monkeypatch):
    tracks = [tmp_path / "1.bin", tmp_path / "2.bin"]
    tracks[0].write_bytes(bytes(build.SECTOR * 3))
    tracks[1].write_bytes(bytes(build.SECTOR * 2))
    monkeypatch.setattr(build, "TRACKS", tracks)
    image = tmp_path / "image.bin"
    image.write_bytes(bytes(build.SECTOR * 5))
    assert build.differences(image) == []
    data = bytearray(build.SECTOR * 5)
    data[build.SECTOR * 4] = 1  # the second sector of the second track
    image.write_bytes(data)
    assert build.differences(image) == [4]
    image.write_bytes(bytes(build.SECTOR * 6))
    assert build.differences(image) == [-1]


def test_cue_positions_count_from_the_start_of_the_disc(tmp_path):
    (tmp_path / "a.bin").write_bytes(bytes(build.SECTOR * 80))
    (tmp_path / "b.bin").write_bytes(bytes(build.SECTOR * 200))
    split = tmp_path / "split.cue"
    split.write_text('FILE "a.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
                     'FILE "b.bin" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n',
                     encoding="utf-8")
    assert build.cue_indices(split) == [(1, 1, 0), (2, 0, 80), (2, 1, 230)]
