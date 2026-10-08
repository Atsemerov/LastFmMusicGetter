from pathlib import Path
from unittest.mock import Mock, call, patch

import pytest
import requests

from lastfm_music_getter.exceptions import ConfigurationError
from lastfm_music_getter.lastfm_scraper import (
    fetch_loved_tracks,
    get_loved_tracks,
    get_total_pages,
    get_tracks_info,
    load_loved_tracks,
    run_scrape,
    save_loved_tracks,
    scrape_loved_tracks,
)
from lastfm_music_getter.models import Track


def test_get_total_pages_returns_total_pages():
    dataset = {
        "lovedtracks": {
            "@attr": {
                "totalPages": "12",
            }
        }
    }

    result = get_total_pages(dataset)

    assert result == 12


def test_get_total_pages_returns_zero_when_total_pages_missing():
    dataset = {
        "lovedtracks": {
            "@attr": {}
        }
    }

    result = get_total_pages(dataset)

    assert result == 0


def test_get_tracks_info_returns_tracks():
    dataset = {
        "lovedtracks": {
            "track": [
                {
                    "artist": {"name": "  Metallica  "},
                    "name": "Nothing Else Matters",
                },
                {
                    "artist": {"name": "Korn"},
                    "name": "Freak On A Leash",
                },
            ]
        }
    }

    result = get_tracks_info(dataset)

    assert result == [
        Track(
            artist="Metallica",
            song="Nothing Else Matters",
        ),
        Track(
            artist="Korn",
            song="Freak On A Leash",
        ),
    ]


def test_get_tracks_info_skips_invalid_track():
    dataset = {
        "lovedtracks": {
            "track": [
                {
                    "artist": {"name": "Metallica"},
                    "name": "Nothing Else Matters",
                },
                {
                    "artist": {},
                    "name": "Broken Track",
                },
                {
                    "artist": {"name": "Korn"},
                    "name": "Freak On A Leash",
                },
            ]
        }
    }

    result = get_tracks_info(dataset)

    assert result == [
        Track(
            artist="Metallica",
            song="Nothing Else Matters",
        ),
        Track(
            artist="Korn",
            song="Freak On A Leash",
        ),
    ]


def test_load_loved_tracks_reads_csv(tmp_path):
    file_path = tmp_path / "loved_tracks.csv"

    file_path.write_text(
        "Metallica;Nothing Else Matters\n"
        "Korn;Blind\n",
        encoding="utf-8",
    )

    result = load_loved_tracks(file_path)

    assert result == [
        Track(
            artist="Metallica",
            song="Nothing Else Matters",
        ),
        Track(
            artist="Korn",
            song="Blind",
        ),
    ]


def test_save_loved_tracks(tmp_path):
    file_path = tmp_path / "loved_tracks.csv"

    tracks = [
        Track(
            artist="Adema",
            song="The Way You Like It",
        ),
        Track(
            artist="Korn",
            song="Got The Life",
        ),
    ]

    save_loved_tracks(tracks, filename=file_path)

    content = file_path.read_text(encoding="utf-8")

    assert content == (
        "Adema;The Way You Like It\n"
        "Korn;Got The Life\n"
    )


def test_get_loved_tracks_returns_response_json():
    expected_data = {
        "lovedtracks": {
            "track": [
                {
                    "name": "The Way You Like It",
                    "artist": {"name": "Adema"},
                }
            ]
        }
    }

    mock_response = Mock()
    mock_response.json.return_value = expected_data

    with patch("lastfm_music_getter.lastfm_scraper.requests.get") as mock_get:
        mock_get.return_value = mock_response

        result = get_loved_tracks(
            username="test_user",
            api_key="test_key",
        )

    assert result == expected_data


def test_get_loved_tracks_sends_correct_request_params():
    with patch("lastfm_music_getter.lastfm_scraper.requests.get") as mock_get:
        mock_get.return_value.json.return_value = {}

        get_loved_tracks(
            username="test_user",
            api_key="test_key",
            limit=25,
            page=3,
        )

    mock_get.assert_called_once_with(
        "http://ws.audioscrobbler.com/2.0/",
        params={
            "method": "user.getLovedTracks",
            "user": "test_user",
            "api_key": "test_key",
            "format": "json",
            "limit": 25,
            "page": 3,
        },
        headers={"User-Agent": "LastFmMusicGetter/0.1"},
        timeout=10,
    )


def test_get_loved_tracks_raises_http_error():
    with patch("lastfm_music_getter.lastfm_scraper.requests.get") as mock_get:
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.HTTPError("Server error")
        mock_get.return_value = mock_response

        with pytest.raises(requests.HTTPError):
            get_loved_tracks(
                username="test_user",
                api_key="test_key",
            )


def test_fetch_loved_tracks_returns_tracks_from_all_pages():

    first_page = {
        "lovedtracks": {
            "@attr": {
                "totalPages": "3",
            },
            "track": [
                {
                    "artist": {"name": "Deftones"},
                    "name": "Drive",
                }
            ]
        }
    }

    second_page = {
        "lovedtracks": {
            "track": [
                {
                    "artist": {"name": "Adema"},
                    "name": "The Way You Like It",
                }
            ]
        }
    }

    third_page = {
        "lovedtracks": {
            "track": [
                {
                    "artist": {"name": "Korn"},
                    "name": "Got The Life",
                }
            ]
        }
    }

    with (
        patch(
            "lastfm_music_getter.lastfm_scraper.get_loved_tracks",
            side_effect=[first_page, second_page, third_page]
        ) as mock_get_loved_tracks
    ):
        result = fetch_loved_tracks(
            username="test_user",
            api_key="test_key",
            request_delay=0,
        )


    assert result == [
        Track(
            artist="Deftones",
            song="Drive",
        ),
        Track(
            artist="Adema",
            song="The Way You Like It",
        ),
        Track(
            artist="Korn",
            song="Got The Life",
        )
    ]

    mock_get_loved_tracks.assert_has_calls([
        call(username="test_user", api_key="test_key", page=1),
        call(username="test_user", api_key="test_key", page=2),
        call(username="test_user", api_key="test_key", page=3),
    ])

    assert mock_get_loved_tracks.call_count == 3


def test_fetch_loved_tracks_raises_when_request_fails():
    first_page = {
        "lovedtracks": {
            "@attr": {
                "totalPages": "3",
            },
            "track": [
                {
                    "artist": {"name": "Deftones"},
                    "name": "Drive",
                }
            ],
        }
    }

    with patch(
        "lastfm_music_getter.lastfm_scraper.get_loved_tracks",
        side_effect=[
            first_page,
            requests.exceptions.RequestException("Server error"),
        ],
    ), pytest.raises(requests.exceptions.RequestException):
        fetch_loved_tracks(
            username="test_user",
            api_key="test_key",
            request_delay=0,
        )


def test_scrape_loved_tracks_fetches_and_saves_tracks():
    tracks = [
        Track(
            artist="Deftones",
            song="Drive",
        ),
        Track(
            artist="Korn",
            song="Got The Life",
        ),
    ]

    with (
        patch(
            "lastfm_music_getter.lastfm_scraper.fetch_loved_tracks",
            return_value=tracks,
        ) as mock_fetch,
        patch(
            "lastfm_music_getter.lastfm_scraper.save_loved_tracks",
        ) as mock_save,
    ):
        scrape_loved_tracks(
            username="test_user",
            api_key="test_key",
            output_file=Path("test.csv"),
            request_delay=0,
        )

    mock_fetch.assert_called_once_with(
        username="test_user",
        api_key="test_key",
        request_delay=0,
    )

    mock_save.assert_called_once_with(
        tracks,
        filename=Path("test.csv"),
    )


def test_run_scrape_raises_if_api_key_is_missing(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.setenv("LASTFM_USERNAME", "test_user")

    with (
        patch("lastfm_music_getter.lastfm_scraper.load_dotenv"),
        pytest.raises(ConfigurationError, match="API_KEY not found!"),
    ):
        run_scrape()


def test_run_scrape_raises_if_username_is_missing(monkeypatch):
    monkeypatch.setenv("API_KEY", "test_key")
    monkeypatch.delenv("LASTFM_USERNAME", raising=False)

    with (
        patch("lastfm_music_getter.lastfm_scraper.load_dotenv"),
        pytest.raises(ConfigurationError, match="LASTFM_USERNAME not found!"),
    ):
        run_scrape()


def test_run_scrape_calls_scrape_loved_tracks(monkeypatch):
    monkeypatch.setenv("API_KEY", "test_key")
    monkeypatch.setenv("LASTFM_USERNAME", "test_user")

    with (
        patch("lastfm_music_getter.lastfm_scraper.load_dotenv"),
        patch("lastfm_music_getter.lastfm_scraper.scrape_loved_tracks") as mock_scrape,
    ):
        run_scrape()

    mock_scrape.assert_called_once_with(
        username="test_user",
        api_key="test_key",
    )


def test_scrape_loved_tracks_does_not_save_when_fetch_fails():
    with (
        patch(
            "lastfm_music_getter.lastfm_scraper.fetch_loved_tracks",
            side_effect=requests.exceptions.RequestException("Server error"),
        ),
        patch(
            "lastfm_music_getter.lastfm_scraper.save_loved_tracks",
        ) as mock_save,pytest.raises(requests.exceptions.RequestException)
    ):
        scrape_loved_tracks(
            username="test_user",
            api_key="test_key",
        )

    mock_save.assert_not_called()