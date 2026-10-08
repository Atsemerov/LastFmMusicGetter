from unittest.mock import Mock

import pytest

from lastfm_music_getter.main import (
    FOUND_TRACKS_FILE,
    INDEX_FILE,
    MUSIC_DIR,
    NOT_FOUND_TRACKS_FILE,
    PLAYLIST_FILE,
    PlaylistPreparationError,
    cli,
    parse_args,
    prepare_playlist,
)
from lastfm_music_getter.models import Track


def test_parse_args_uses_default_values(monkeypatch):
    monkeypatch.setattr("sys.argv", ["program", "index"])

    args = parse_args()

    assert args.command == "index"
    assert args.music_dir == MUSIC_DIR
    assert args.force_reindex is False


def test_parse_args_accepts_music_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "sys.argv",
        ["program", "--music-dir", str(tmp_path), "index"],
    )

    args = parse_args()

    assert args.command == "index"
    assert args.music_dir == tmp_path
    assert args.force_reindex is False


def test_parse_args_accepts_force_reindex(monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        ["program", "index", "--force-reindex"],
    )

    args = parse_args()

    assert args.command == "index"
    assert args.force_reindex is True
    assert args.music_dir == MUSIC_DIR


def test_parse_args_accepts_all_arguments(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "sys.argv",
        [
            "program",
            "--music-dir",
            str(tmp_path),
            "index",
            "--force-reindex",
        ],
    )

    args = parse_args()

    assert args.command == "index"
    assert args.music_dir == tmp_path
    assert args.force_reindex is True


def test_parse_args_rejects_nonexistent_music_dir(monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        ["program", "--music-dir", "does-not-exist"],
    )

    with pytest.raises(SystemExit):
        parse_args()


def test_prepare_playlist_raises_if_loved_tracks_file_missing(
        monkeypatch,
        tmp_path,
):
    loved_tracks_file = tmp_path / "loved_tracks.csv"

    monkeypatch.setattr(
        "lastfm_music_getter.main.LOVED_TRACKS_FILE",
        loved_tracks_file,
    )

    with pytest.raises(PlaylistPreparationError, match="Loved tracks file not found"):
        prepare_playlist()


def test_prepare_playlist_raises_if_loved_tracks_file_empty(
        monkeypatch,
        tmp_path,
):
    loved_tracks_file = tmp_path / "loved_tracks.csv"
    loved_tracks_file.touch()

    monkeypatch.setattr(
        "lastfm_music_getter.main.LOVED_TRACKS_FILE",
        loved_tracks_file,
    )

    with pytest.raises(
            PlaylistPreparationError,
            match="No loved tracks found",
    ):
        prepare_playlist()


def test_prepare_playlist_raises_if_no_tracks_found(
        monkeypatch,
        tmp_path,
):
    loved_tracks_file = tmp_path / "loved_tracks.csv"
    loved_tracks_file.write_text(
        "Metallica;Nothing Else Matters\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.LOVED_TRACKS_FILE",
        loved_tracks_file,
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.build_or_update_index",
        lambda **kwargs: {},
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.search_songs",
        lambda **kwargs: ({}, [])
    )

    with pytest.raises(
            PlaylistPreparationError,
            match="No loved tracks were found",
    ):
        prepare_playlist(music_dir=tmp_path)


def test_prepare_playlist_returns_found_tracks_when_some_tracks_are_missing(
        monkeypatch,
        tmp_path,
):
    loved_tracks_file = tmp_path / "loved_tracks.csv"
    loved_tracks_file.write_text(
        "Metallica;Nothing Else Matters\n"
        "Nirvana;Smells Like Teen Spirit\n"
        "Queen;Bohemian Rhapsody\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.LOVED_TRACKS_FILE",
        loved_tracks_file,
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.build_or_update_index",
        lambda **kwargs: {},
    )

    found_tracks = {
        Track(
            artist="Metallica",
            song="Nothing Else Matters",
        ): tmp_path / "Nothing Else Matters.mp3",
        Track(
            artist="Queen",
            song="Bohemian Rhapsody",
        ): tmp_path / "Bohemian Rhapsody.mp3",
    }

    not_found_track = Track(
        artist="Nirvana",
        song="Smells Like Teen Spirit",
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.search_songs",
        lambda **kwargs: (found_tracks, [not_found_track])
    )

    save_found_mock = Mock()
    save_not_found_mock = Mock()

    monkeypatch.setattr(
        "lastfm_music_getter.main.save_found_tracks",
        save_found_mock,
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.save_not_found_tracks",
        save_not_found_mock,
    )

    result = prepare_playlist(music_dir=tmp_path)

    assert result == list(found_tracks.values())
    save_found_mock.assert_called_once_with(
        file=FOUND_TRACKS_FILE,
        songs=found_tracks,
    )

    save_not_found_mock.assert_called_once_with(
        file=NOT_FOUND_TRACKS_FILE,
        tracks=[not_found_track],
    )


def test_cli_index(monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        [
            "program",
            "index",
            "--force-reindex",
        ],
    )

    build_index_mock = Mock()

    monkeypatch.setattr(
        "lastfm_music_getter.main.build_or_update_index",
        build_index_mock,
    )

    cli()

    build_index_mock.assert_called_once_with(
        music_root=MUSIC_DIR,
        index_path=INDEX_FILE,
        force_reindex=True,
    )


def test_cli_scrape(monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        ["program", "scrape"],
    )

    scrape_mock = Mock()

    monkeypatch.setattr(
        "lastfm_music_getter.main.run_scrape",
        scrape_mock,
    )

    cli()

    scrape_mock.assert_called_once_with()


def test_cli_playlist(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "sys.argv",
        [
            "program",
            "--music-dir",
            str(tmp_path),
            "playlist",
        ],
    )

    music_files = [
        tmp_path / "song1.mp3",
        tmp_path / "song2.mp3",
    ]

    prepare_mock = Mock(return_value=music_files)
    create_playlist_mock = Mock()

    monkeypatch.setattr(
        "lastfm_music_getter.main.prepare_playlist",
        prepare_mock,
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.create_wpl_playlist",
        create_playlist_mock,
    )

    cli()

    prepare_mock.assert_called_once_with(
        music_dir=tmp_path,
    )

    create_playlist_mock.assert_called_once_with(
        playlist_path=PLAYLIST_FILE,
        music_files=music_files,
    )


def test_cli_play(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "sys.argv",
        [
            "program",
            "--music-dir",
            str(tmp_path),
            "play",
        ],
    )

    music_files = [
        tmp_path / "song1.mp3",
        tmp_path / "song2.mp3",
    ]
    create_wpl_playlist_mock = Mock()
    prepare_mock = Mock(return_value=music_files)
    run_playlist_mock = Mock()

    monkeypatch.setattr(
        "lastfm_music_getter.main.create_wpl_playlist",
        create_wpl_playlist_mock,
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.prepare_playlist",
        prepare_mock,
    )

    monkeypatch.setattr(
        "lastfm_music_getter.main.run_playlist",
        run_playlist_mock,
    )

    cli()

    prepare_mock.assert_called_once_with(
        music_dir=tmp_path,
    )

    create_wpl_playlist_mock.assert_called_once_with(
        playlist_path=PLAYLIST_FILE,
        music_files=music_files,
    )

    run_playlist_mock.assert_called_once_with(
        PLAYLIST_FILE,
    )
