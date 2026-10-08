import csv
import logging
from pathlib import Path

from .models import IndexedTrack, Track
from .music_index import normalize

logger = logging.getLogger(__name__)


def search_songs(
    index: dict[Path, IndexedTrack],
    songs: list[Track],
) -> tuple[
    dict[Track, Path],
    list[Track]
]:
    """Find local files matching the given tracks."""
    logger.info("Starting search for %d songs", len(songs))

    search_index = {
        (track.artist, track.song): path
        for path, track in index.items()
    }

    result: dict[Track, Path] = {}
    not_found = []

    for track in songs:
        key = (
            normalize(track.artist),
            normalize(track.song),
        )

        if key in search_index:
            logger.debug("Song found: %s", track)
            result[track] = search_index[key]
        else:
            logger.debug("Song not found: %s", track)
            not_found.append(track)

    logger.info("Songs found: %d", len(result))

    if not_found:
        logger.warning("Songs not found: %d", len(not_found))

    return result, not_found


def save_found_tracks(
    file: str | Path,
    songs: dict[Track, Path],
) -> None:
    """Save found tracks and their paths to a CSV file."""
    file = Path(file)

    with file.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as output:
        writer = csv.writer(output, delimiter=";")

        writer.writerow([
            "artist",
            "title",
            "path",
        ])

        for track, path in songs.items():
            writer.writerow([
                track.artist,
                track.song,
                str(path),
            ])


def save_not_found_tracks(
    file: str | Path,
    tracks: list[Track],
) -> None:
    file = Path(file)

    with file.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as output:
        writer = csv.writer(output, delimiter=";")
        writer.writerow(["artist", "title"])
        writer.writerows(
            (track.artist, track.song)
            for track in tracks
        )