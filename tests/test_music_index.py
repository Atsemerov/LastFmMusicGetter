import pickle
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from lastfm_music_getter import music_index
from lastfm_music_getter.music_index import (
    IndexedTrack,
    build_indexed_track,
    build_or_update_index,
    get_song_metadata,
    load_index,
    normalize,
    save_index,
)


@pytest.fixture
def song_file(tmp_path):
    song_path = tmp_path / "song.mp3"
    song_path.touch()
    return song_path


@pytest.fixture
def index_path(tmp_path):
    return tmp_path / "music_index.pkl"

@pytest.fixture
def sample_index():
    return {
        Path("song.mp3"): IndexedTrack(
            artist="test artist",
            song="test song",
            size=123,
            mtime_ns=456,
        )
    }


@pytest.mark.parametrize(
    "value, expected",
    [
        ("METALLICA", "metallica"),
        ("  Metallica  ", "metallica"),
        ("  Metallica   Black  ", "metallica black"),
    ],
)
def test_normalize(value, expected):
    assert normalize(value) == expected


def test_normalize_handles_tabs_and_newlines():
    assert normalize("Metallica\t\nBlack") == "metallica black"


def test_normalize_empty_string():
    assert normalize("") == ""


def test_normalize_whitespace_only():
    assert normalize("   \t\n  ") == ""


def test_normalize_cyrillic():
    assert normalize("  МЕТАЛЛИКА  ") == "металлика"



def test_get_song_metadata():
    fake_audio = Mock()

    fake_audio.get.side_effect = {
        "artist": ["Metallica"],
        "title": ["Nothing Else Matters"],
    }.get

    with patch.object(
        music_index,
        "EasyID3",
        return_value=fake_audio,
    ) as mock_easyid3:

        result = get_song_metadata(Path("song.mp3"))

    assert result == ("Metallica", "Nothing Else Matters")

    mock_easyid3.assert_called_once_with(Path("song.mp3"))


def test_get_song_metadata_returns_none_on_error():
    with patch.object(
        music_index,
        "EasyID3",
        side_effect=RuntimeError("Broken MP3"),
    ):
        result = get_song_metadata(Path("broken.mp3"))

    assert result is None


def test_get_song_metadata_returns_none_when_metadata_read_fails():
    fake_audio = Mock()
    fake_audio.get.side_effect = RuntimeError("Broken ID3 tag")

    with patch.object(
        music_index,
        "EasyID3",
        return_value=fake_audio,
    ):
        result = get_song_metadata(Path("broken.mp3"))

    assert result is None


def test_get_song_metadata_returns_none_when_metadata_value_is_empty():
    fake_audio = Mock()

    fake_audio.get.side_effect = lambda key, default: {
        "artist": [],
        "title": ["Nothing Else Matters"],
    }.get(key, default)

    with patch.object(
        music_index,
        "EasyID3",
        return_value=fake_audio,
    ):
        result = get_song_metadata(Path("song.mp3"))

    assert result is None


@pytest.mark.parametrize(
    "metadata, expected",
    [
        (
                {"artist": [], "title": ["Nothing Else Matters"]},
                ("Unknown", "Nothing Else Matters"),
        )
    ],
)
def test_get_song_metadata_uses_unknown_for_missing_tags(
    metadata,
    expected,
):
    fake_audio = Mock()

    fake_audio.get.side_effect = lambda key: metadata.get(key)

    with patch.object(
        music_index,
        "EasyID3",
        return_value=fake_audio,
    ):
        result = get_song_metadata(Path("song.mp3"))

    assert result == expected


def test_build_or_update_index_adds_new_file(tmp_path, index_path):
    music_root = tmp_path / "music"
    music_root.mkdir()

    song_path = music_root / "song.mp3"
    song_path.touch()

    file_info = song_path.stat()

    expected_track = IndexedTrack(
        artist="new artist",
        song="new song",
        size=file_info.st_size,
        mtime_ns=file_info.st_mtime_ns,
    )

    with patch("lastfm_music_getter.music_index.build_indexed_track") as mock_build:
        mock_build.return_value = expected_track

        result = build_or_update_index(
            music_root=music_root,
            index_path=index_path,
        )

    assert result[song_path] == expected_track

    mock_build.assert_called_once_with(
        song_path,
        file_info,
    )


def test_build_or_update_index_skips_unchanged_file(tmp_path, index_path):
    music_root = tmp_path / "music"
    music_root.mkdir()

    song_path = music_root / "song.mp3"
    song_path.touch()

    file_info = song_path.stat()

    existing_track = IndexedTrack(
        artist="test artist",
        song="test song",
        size=file_info.st_size,
        mtime_ns=file_info.st_mtime_ns,
    )

    with index_path.open("wb") as f:
        pickle.dump({song_path: existing_track}, f)

    with patch(
        "lastfm_music_getter.music_index.build_indexed_track"
    ) as mock_build:
        result = build_or_update_index(
            music_root=music_root,
            index_path=index_path,
        )

    mock_build.assert_not_called()
    assert result[song_path] == existing_track


def test_build_or_update_index_updates_changed_file(tmp_path, index_path):
    music_root = tmp_path / "music"
    music_root.mkdir()

    song_path = music_root / "song.mp3"
    song_path.touch()

    file_info = song_path.stat()

    existing_track = IndexedTrack(
        artist="old artist",
        song="old song",
        size=file_info.st_size,
        mtime_ns=file_info.st_mtime_ns,
    )

    with index_path.open("wb") as f:
        pickle.dump({song_path: existing_track}, f)

    song_path.write_bytes(b"x")

    updated_file_info = song_path.stat()

    expected_track = IndexedTrack(
        artist="new artist",
        song="new song",
        size=updated_file_info.st_size,
        mtime_ns=updated_file_info.st_mtime_ns,
    )

    with patch(
        "lastfm_music_getter.music_index.build_indexed_track"
    ) as mock_build:
        mock_build.return_value = expected_track

        result = build_or_update_index(
            music_root=music_root,
            index_path=index_path,
        )

    mock_build.assert_called_once_with(
        song_path,
        updated_file_info,
    )

    assert result[song_path] == expected_track


def test_build_or_update_index_skips_file_when_metadata_unavailable(tmp_path, index_path):
    music_root = tmp_path / "music"
    music_root.mkdir()

    song_path = music_root / "song.mp3"
    song_path.touch()

    file_info = song_path.stat()

    with patch(
        "lastfm_music_getter.music_index.build_indexed_track"
    ) as mock_build:
        mock_build.return_value = None

        result = build_or_update_index(
            music_root=music_root,
            index_path=index_path,
        )

    mock_build.assert_called_once_with(song_path, file_info)
    assert song_path not in result


def test_build_or_update_index_preserves_existing_entries(
    tmp_path,
    index_path,
):
    music_root = tmp_path / "music"
    music_root.mkdir()

    song_path = music_root / "song.mp3"
    song_path.touch()

    new_song_path = music_root / "new_song.mp3"
    new_song_path.touch()

    file_info = song_path.stat()
    new_file_info = new_song_path.stat()

    existing_track = IndexedTrack(
        artist="old artist",
        song="old song",
        size=file_info.st_size,
        mtime_ns=file_info.st_mtime_ns,
    )

    new_track = IndexedTrack(
        artist="new artist",
        song="new song",
        size=new_file_info.st_size,
        mtime_ns=new_file_info.st_mtime_ns,
    )

    with index_path.open("wb") as f:
        pickle.dump(
            {song_path: existing_track},
            f,
        )

    with patch(
        "lastfm_music_getter.music_index.build_indexed_track"
    ) as mock_build:
        mock_build.return_value = new_track

        result = build_or_update_index(
            music_root=music_root,
            index_path=index_path,
        )

    assert result[song_path] == existing_track
    assert result[new_song_path] == new_track
    mock_build.assert_called_once_with(new_song_path, new_file_info)


def test_build_or_update_index_force_reindex(tmp_path, index_path):
    music_root = tmp_path / "music"
    music_root.mkdir()

    song_file = music_root / "song.mp3"
    song_file.write_bytes(b"audio")

    old_track = IndexedTrack(
        artist="old artist",
        song="old song",
        size=song_file.stat().st_size,
        mtime_ns=song_file.stat().st_mtime_ns,
    )

    new_track = IndexedTrack(
        artist="new artist",
        song="new song",
        size=song_file.stat().st_size,
        mtime_ns=song_file.stat().st_mtime_ns,
    )

    save_index({song_file: old_track}, index_path)

    with patch(
        "lastfm_music_getter.music_index.build_indexed_track",
        return_value=new_track,
    ) as mock_build:
        result = build_or_update_index(
            music_root=music_root,
            index_path=index_path,
            force_reindex=True,
        )

    assert result == {song_file: new_track}
    mock_build.assert_called_once()


def test_build_indexed_track_metadata_unavailable(song_file):
    file_info = song_file.stat()

    with patch("lastfm_music_getter.music_index.get_song_metadata") as mock_get_metadata:
        mock_get_metadata.return_value = None

        result = build_indexed_track(
            file_path=song_file,
            file_info=file_info,
        )

    assert result is None
    mock_get_metadata.assert_called_once_with(song_file)


def test_build_indexed_track_returns_indexed_track(song_file):
    file_info = song_file.stat()


    with patch("lastfm_music_getter.music_index.get_song_metadata") as mock_get_metadata:
        mock_get_metadata.return_value = ("New Artist", "New Song")

        result = build_indexed_track(
            file_path=song_file,
            file_info=file_info,
        )

    assert result == IndexedTrack(
        artist="new artist",
        song="new song",
        size=file_info.st_size,
        mtime_ns=file_info.st_mtime_ns,
    )
    mock_get_metadata.assert_called_once_with(song_file)


def test_save_index(index_path, sample_index):
    save_index(sample_index, index_path)

    assert index_path.exists()

    with index_path.open("rb") as f:
        loaded_index = pickle.load(f)

    assert loaded_index == sample_index


def test_load_index_existing_file(index_path, sample_index):
    with index_path.open("wb") as f:
        pickle.dump(sample_index, f)

    result = load_index(index_path)

    assert result == sample_index


def test_load_index_returns_empty_dict_when_file_does_not_exist(index_path):

    result = load_index(index_path)

    assert result == {}