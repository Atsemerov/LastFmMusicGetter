import logging
import os
import pickle
import time
from functools import wraps
from pathlib import Path

from mutagen.easyid3 import EasyID3

from .config import INDEX_FILE
from .models import IndexedTrack

logger = logging.getLogger(__name__)


def timer(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            minutes = int(elapsed // 60)
            seconds = elapsed % 60

            logger.info(
                "%s finished in %d minutes %.2f seconds",
                func.__name__,
                minutes,
                seconds,
            )

    return wrapper


def normalize(text: str) -> str:
    """bring the text (artist and song) to the unified form"""
    text = ' '.join(text.strip().lower().split())
    return text


def get_song_metadata(file_path: Path) -> tuple[str, str] | None:
    """ read MP-3 tags """

    try:
        audio = EasyID3(file_path)
        artists = audio.get("artist")
        titles = audio.get("title")

        artist = artists[0] if artists else "Unknown"
        title = titles[0] if titles else "Unknown"
        return artist, title
    except Exception:
        logger.exception(
            "Failed to read metadata: %s",
            file_path,
        )
        return None


def load_index(index_path: Path = INDEX_FILE) -> dict[Path, IndexedTrack]:
    """loads the index from pickle-file."""

    if index_path.exists():
        logger.info(
            "Loading existing index: %s",
            index_path,
        )
        with index_path.open('rb') as f:
            index = pickle.load(f)
    else:
        logger.info(
            "Index not found. Creating a new index."
        )

        index = {}

    return index


def save_index(index: dict[Path, IndexedTrack], index_path: Path) -> None:
    logger.info(
        "Saving index to: %s",
        index_path,
    )

    with index_path.open('wb') as pkl_file:
        pickle.dump(index, pkl_file)

    logger.info(
        "Index saved successfully. Total records: %d",
        len(index),
    )


def build_indexed_track(file_path: Path, file_info: os.stat_result) -> IndexedTrack | None:
    metadata = get_song_metadata(file_path)

    if metadata is None:
        return None

    artist, title = metadata
    artist = normalize(artist)
    title = normalize(title)

    return IndexedTrack(
        artist=artist,
        song=title,
        size=file_info.st_size,
        mtime_ns=file_info.st_mtime_ns,
    )


@timer
def build_or_update_index(music_root: Path | str, index_path: Path = INDEX_FILE, force_reindex: bool = False) -> dict[Path, IndexedTrack]:
    """Build or update the music index for all MP3 files under music_root."""

    if force_reindex:
        index = {}
        logger.info("Force re-index enabled. Rebuilding index from scratch.")
    else:
        index = load_index(index_path)

    logger.info(
        "Already indexed files: %d",
        len(index),
    )

    updated_files_count  = 0
    errors = 0

    music_root = Path(music_root)

    logger.info(
        "Starting music scan: %s",
        music_root,
    )

    for file_path in music_root.rglob("*.mp3"):
        file_info = file_path.stat()

        logger.debug(
            "Processing file: %s",
            file_path,
        )

        indexed_track = index.get(file_path)

        if indexed_track is not None and (
                file_info.st_mtime_ns == indexed_track.mtime_ns
                and file_info.st_size == indexed_track.size
        ):
            continue

        indexed_track = build_indexed_track(file_path, file_info)

        if indexed_track is None:
            errors += 1
            continue

        index[file_path] = indexed_track
        updated_files_count  += 1
        logger.debug(
            "Added to index: %s - %s",
            indexed_track.artist,
            indexed_track.song,
        )

    save_index(index, index_path)

    logger.info("Indexed new or changed files: %s", updated_files_count )
    if errors:
        logger.warning("errors: %s", errors)
    return index
