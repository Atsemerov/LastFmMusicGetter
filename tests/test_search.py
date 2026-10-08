import csv
from pathlib import Path

from lastfm_music_getter.models import IndexedTrack, Track
from lastfm_music_getter.search import (
    save_found_tracks,
    save_not_found_tracks,
    search_songs,
)


def test_search_songs_finds_track():
    song_path = Path("music/song.mp3")

    indexed_track = IndexedTrack(
        artist="metallica",
        song="nothing else matters",
        size=123,
        mtime_ns=456,
    )

    index = {
        song_path: indexed_track,
    }

    loved_track = Track(
        artist="Metallica",
        song="Nothing Else Matters",
    )

    result = search_songs(index, [loved_track])

    assert result == ({
        loved_track: song_path,

    }, [])


def test_search_songs_finds_multiple_tracks():
    first_path = Path("music/song1.mp3")
    second_path = Path("music/song2.mp3")

    index = {
        first_path: IndexedTrack(
            artist="metallica",
            song="nothing else matters",
            size=123,
            mtime_ns=456,
        ),
        second_path: IndexedTrack(
            artist="korn",
            song="freak on a leash",
            size=789,
            mtime_ns=101112,
        ),
    }

    first_track = Track(
        artist="Metallica",
        song="Nothing Else Matters",
    )
    second_track = Track(
        artist="Korn",
        song="Freak On A Leash",
    )

    result = search_songs(
        index,
        [first_track, second_track],
    )

    assert result == ({
        first_track: first_path,
        second_track: second_path,
    }, [])


def test_search_songs_with_empty_songs():
    index = {
        Path("music/song.mp3"): IndexedTrack(
            artist="metallica",
            song="nothing else matters",
            size=123,
            mtime_ns=456,
        )
    }

    result = search_songs(index, [])

    assert result == ({}, [])

def test_search_songs_separates_found_and_not_found_tracks():
    found_path = Path("music/metallica.mp3")

    index = {
        found_path: IndexedTrack(
            artist="metallica",
            song="nothing else matters",
            size=123,
            mtime_ns=456,
        )
    }

    found_track = Track(
        artist="Metallica",
        song="Nothing Else Matters",
    )
    missing_track = Track(
        artist="Korn",
        song="Freak On A Leash",
    )

    result = search_songs(
        index,
        [found_track, missing_track],
    )

    assert result == ({
        found_track: found_path,
    }, [missing_track])


def test_save_found_tracks_writes_track(tmp_path):
    file_path = tmp_path / "found_tracks.csv"

    track = Track(
        artist="Metallica",
        song="Nothing Else Matters",
    )
    song_path = Path("music/metallica.mp3")

    songs = {
        track: song_path,
    }

    save_found_tracks(file_path, songs)

    with file_path.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file, delimiter=";"))

    assert rows == [
        ["artist", "title", "path"],
        ["Metallica", "Nothing Else Matters", str(song_path)],
    ]


def test_save_not_found_tracks_writes_tracks(tmp_path):
    file_path = tmp_path / "not_found_tracks.csv"

    missing_track = Track(
        artist="Metallica",
        song="Nothing Else Matters",
    )

    missing_track2 = Track(
        artist="Korn",
        song="Blind",
    )

    not_found_tracks = [missing_track, missing_track2]

    save_not_found_tracks(file_path, not_found_tracks)

    with file_path.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file, delimiter=";"))

    assert rows == [
        ["artist", "title"],
        ["Metallica", "Nothing Else Matters"],
        ["Korn", "Blind"]
    ]