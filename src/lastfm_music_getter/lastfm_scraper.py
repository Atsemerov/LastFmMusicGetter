import csv
import logging
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

from .config import LOVED_TRACKS_FILE
from .exceptions import ConfigurationError
from .models import Track

API_URL = "http://ws.audioscrobbler.com/2.0/"

REQUEST_DELAY = 2.0

logger = logging.getLogger(__name__)




def get_loved_tracks(
    username: str,
    api_key: str,
    limit: int = 50,
    page: int = 1,
    max_retries: int = 3,
) -> dict:
    """Fetch one page of loved tracks with retries for transient errors."""
    params = {
        "method": "user.getLovedTracks",
        "user": username,
        "api_key": api_key,
        "format": "json",
        "limit": limit,
        "page": page,
    }

    headers = {"User-Agent": "LastFmMusicGetter/0.1"}

    for attempt in range(max_retries + 1):
        try:
            response = requests.get(
                API_URL,
                params=params,
                headers=headers,
                timeout=10,
            )
            response.raise_for_status()
            return response.json()


        except requests.HTTPError as error:
            status = (
                error.response.status_code
                if error.response is not None
                else None
            )

            if status not in {500, 502, 503, 504}:
                raise

            if attempt == max_retries:
                raise

            logger.warning(
                "Last.fm returned HTTP %s for page %s. "
                "Retrying (%s/%s)...",
                status,
                page,
                attempt + 1,
                max_retries,
            )

        except requests.exceptions.Timeout:
            if attempt == max_retries:
                raise

            logger.warning(
                "Request timed out for page %s. Retrying (%s/%s)...",
                page,
                attempt + 1,
                max_retries,
            )

        except requests.exceptions.ConnectionError:
            if attempt == max_retries:
                raise

            logger.warning(
                "Connection failed for page %s. Retrying (%s/%s)...",
                page,
                attempt + 1,
                max_retries,
            )

        time.sleep(2 ** attempt)

    raise RuntimeError("Request retries exhausted")



def get_tracks_info(dataset: dict) -> list[Track]:
    """Extract Track objects from a Last.fm API response."""
    tracks = dataset.get("lovedtracks", {}).get("track", [])

    logger.info("Found tracks: %s", len(tracks))

    result = []

    for track in tracks:
        try:
            artist = track["artist"]["name"].strip()
            song = track["name"].strip()
        except (KeyError, TypeError, AttributeError) as error:
            logger.error("Failed to parse track: %s", error)
            continue

        result.append(
            Track(
                artist=artist,
                song=song,
            )
        )

    return result


def get_total_pages(dataset: dict) -> int:
    """Extract total page count from a Last.fm API response."""
    return int(
        dataset
        .get("lovedtracks", {})
        .get("@attr", {})
        .get("totalPages", 0)
    )


def save_loved_tracks(
    tracks: list[Track],
    filename: Path = LOVED_TRACKS_FILE
) -> None:
    """Append or write tracks to the CSV file."""
    with filename.open(
        mode='w',
        encoding="utf-8",
        newline="",
    ) as out:
        writer = csv.writer(
            out,
            delimiter=";",
            lineterminator="\r\n",
        )

        writer.writerows(
            (track.artist, track.song)
            for track in tracks
        )


def load_loved_tracks(file_path: Path = LOVED_TRACKS_FILE) -> list[Track]:
    """Load loved tracks from the CSV file."""
    with file_path.open(
        mode="r",
        encoding="utf-8",
        newline="",
    ) as file:
        reader = csv.DictReader(
            file,
            fieldnames=["artist", "song"],
            delimiter=";",
        )

        return [
            Track(
                artist=row["artist"],
                song=row["song"],
            )
            for row in reader
        ]


def fetch_loved_tracks(
    username: str,
    api_key: str,
    request_delay: float = REQUEST_DELAY,
) -> list[Track]:
    """Fetch all loved tracks."""
    first_page = get_loved_tracks(
        username=username,
        api_key=api_key,
        page=1,
    )

    total_pages = get_total_pages(first_page)
    all_tracks = []

    for page in range(1, total_pages + 1):
        try:
            if page == 1:
                dataset = first_page
            else:
                dataset = get_loved_tracks(
                    username=username,
                    api_key=api_key,
                    page=page,
                )

            tracks = get_tracks_info(dataset)
            all_tracks.extend(tracks)

        except requests.exceptions.RequestException:
            logger.exception(
                "Request failed for page: %s",
                page,
            )
            raise

        except Exception:
            logger.exception(
                "Unexpected error for page: %s",
                page,
            )
            raise

        if page < total_pages and request_delay > 0:
            time.sleep(request_delay)

    return all_tracks


def scrape_loved_tracks(
    username: str,
    api_key: str,
    output_file: Path = LOVED_TRACKS_FILE,
    request_delay: float = REQUEST_DELAY,
) -> None:
    """Fetch all loved tracks and save them to a CSV file."""
    tracks = fetch_loved_tracks(
        username=username,
        api_key=api_key,
        request_delay=request_delay,
    )

    save_loved_tracks(
        tracks,
        filename=output_file,
    )


def run_scrape() -> None:
    """Application entry point for Last.fm scraping."""
    if getattr(sys, "frozen", False):
        env_path = Path(sys.executable).resolve().parent / ".env"
    else:
        env_path = Path(__file__).resolve().parents[2] / ".env"

    load_dotenv(env_path)

    api_key = os.getenv("API_KEY")
    username = os.getenv("LASTFM_USERNAME")

    if not api_key:
        raise ConfigurationError("API_KEY not found!")

    if not username:
        raise ConfigurationError("LASTFM_USERNAME not found!")

    scrape_loved_tracks(
        username=username,
        api_key=api_key,
    )
