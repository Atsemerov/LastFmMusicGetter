import argparse
import logging
from pathlib import Path

from .config import (
    FOUND_TRACKS_FILE,
    INDEX_FILE,
    LOG_FILE,
    LOVED_TRACKS_FILE,
    MUSIC_DIR,
    NOT_FOUND_TRACKS_FILE,
    PLAYLIST_FILE,
    setup_directories,
)
from .create_playlist import create_wpl_playlist, run_playlist
from .exceptions import ConfigurationError, PlaylistPreparationError
from .lastfm_scraper import load_loved_tracks, run_scrape
from .music_index import build_or_update_index
from .search import save_found_tracks, save_not_found_tracks, search_songs

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8",
    )

    console_handler = logging.StreamHandler()

    file_handler.setLevel(logging.DEBUG)
    console_handler.setLevel(logging.INFO)

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            file_handler,
            console_handler,
        ],
    )


def prepare_playlist(music_dir: Path = MUSIC_DIR) -> list[Path]:
    if not LOVED_TRACKS_FILE.exists():
        raise PlaylistPreparationError(
            f"Loved tracks file not found: {LOVED_TRACKS_FILE}. "
            "Run 'lastfm-music-getter scrape' first."
        )

    loved_tracks = load_loved_tracks(LOVED_TRACKS_FILE)

    if not loved_tracks:
        raise PlaylistPreparationError(
            "No loved tracks found. "
            "Run 'lastfm-music-getter scrape' to update your loved tracks."
        )

    index = build_or_update_index(
        music_root=music_dir,
        index_path=INDEX_FILE,
    )

    found_tracks, not_found_tracks = search_songs(
        index=index,
        songs=loved_tracks,
    )

    if not found_tracks:
        raise PlaylistPreparationError(
            "No loved tracks were found in the local music library."
        )

    if not_found_tracks:
        logger.warning(
            "Only %d of %d loved tracks were found.",
            len(found_tracks),
            len(loved_tracks),
        )

        save_not_found_tracks(
            file=NOT_FOUND_TRACKS_FILE,
            tracks=not_found_tracks,
        )
    else:
        NOT_FOUND_TRACKS_FILE.unlink(missing_ok=True)

    save_found_tracks(
        file=FOUND_TRACKS_FILE,
        songs=found_tracks,
    )

    return list(found_tracks.values())


def parse_args():
    parser = argparse.ArgumentParser(
        description="Collect and match Last.fm loved tracks with local music files."
    )

    parser.add_argument(
        "--music-dir",
        type=existing_directory,
        default=MUSIC_DIR,
        help="Path to the local music library.",
    )

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "scrape",
        help="Get the current list of loved tracks from Last.fm.",
    )

    index_parser = subparsers.add_parser(
        "index",
        help="Build or update the local music index.",
    )

    index_parser.add_argument(
        "--force-reindex",
        action="store_true",
        help="Rebuild the music index from scratch.",
    )


    subparsers.add_parser(
        "playlist",
        help="Create a playlist from Last.fm loved tracks.",
    )

    subparsers.add_parser(
        "play",
        help="Play the found tracks using Windows Media Player.",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="lastfm-music-getter 0.1.0",
    )

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        raise SystemExit(0)

    return args


def existing_directory(value: str) -> Path:
    path = Path(value)

    if not path.is_dir():
        raise argparse.ArgumentTypeError(
            f"Directory does not exist: {path}"
        )

    return path


def cli() -> None:
    try:
        args = parse_args()

        setup_directories()
        setup_logging()

        if args.command == "index":
            build_or_update_index(
                music_root=args.music_dir,
                index_path=INDEX_FILE,
                force_reindex=args.force_reindex,
            )

        elif args.command == "scrape":
            run_scrape()

        elif args.command == "playlist":
            music_files = prepare_playlist(
                music_dir=args.music_dir,
            )

            create_wpl_playlist(
                playlist_path=PLAYLIST_FILE,
                music_files=music_files,
            )

        elif args.command == "play":
            music_files = prepare_playlist(
                music_dir=args.music_dir,
            )

            create_wpl_playlist(
                playlist_path=PLAYLIST_FILE,
                music_files=music_files,
            )

            run_playlist(PLAYLIST_FILE)
    except (ConfigurationError, PlaylistPreparationError) as exc:
        logger.error("%s", exc)
        raise SystemExit(1)




if __name__ == "__main__":
    cli()