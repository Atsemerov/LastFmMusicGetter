from pathlib import Path
from unittest.mock import patch

from lastfm_music_getter.config import PLAYLIST_FILE
from lastfm_music_getter.create_playlist import create_wpl_playlist, run_playlist


def test_create_wpl_playlist(tmp_path):
    playlist_path = tmp_path / "playlist.wpl"

    music_files = [
        Path(r"C:\Music\Metallica\One.mp3"),
        Path(r"C:\Music\Korn\Freak On a Leash.mp3"),
    ]

    create_wpl_playlist(playlist_path, music_files)

    content = playlist_path.read_text(encoding="utf-8")

    assert '<meta name="ItemCount" content="2"/>' in content
    assert r'<media src="C:\Music\Metallica\One.mp3"/>' in content
    assert r'<media src="C:\Music\Korn\Freak On a Leash.mp3"/>' in content


def test_create_wpl_playlist_escapes_xml_characters(tmp_path):
    playlist_path = tmp_path / "playlist.wpl"

    music_files = [
        Path(r"C:\Music\AC&DC\Rock <The Best>.mp3"),
    ]

    create_wpl_playlist(playlist_path, music_files)

    content = playlist_path.read_text(encoding="utf-8")

    assert r"C:\Music\AC&amp;DC\Rock &lt;The Best&gt;.mp3" in content


def test_create_wpl_playlist_with_no_music_files(tmp_path):
    playlist_path = tmp_path / "playlist.wpl"

    create_wpl_playlist(playlist_path, [])

    content = playlist_path.read_text(encoding="utf-8")

    assert '<meta name="ItemCount" content="0"/>' in content
    assert "<seq>" in content
    assert "</seq>" in content


def test_run_playlist_starts_wmp():


    with patch("lastfm_music_getter.create_playlist.subprocess.Popen") as mock_popen:
        run_playlist(
            playlist_path=PLAYLIST_FILE,
            wmp_path=r"C:\Program Files\Windows Media Player\wmplayer.exe",
        )

    mock_popen.assert_called_once_with(
        [

            r"C:\Program Files\Windows Media Player\wmplayer.exe",
            str(PLAYLIST_FILE),
        ],
        shell=False,
    )
