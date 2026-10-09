import os
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # Собранное приложение: папка, в которой находится .exe
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    # Запуск из исходников: корень проекта
    BASE_DIR = Path(__file__).resolve().parent.parent.parent

MUSIC_DIR = Path(os.getenv("MUSIC_DIR", "C:/Music"))

DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
OUTPUT_DIR = BASE_DIR / "output"

LOVED_TRACKS_FILE = DATA_DIR / "loved_tracks.csv"
INDEX_FILE = DATA_DIR / "music_index.pkl"
FOUND_TRACKS_FILE = OUTPUT_DIR / "found_tracks.csv"
NOT_FOUND_TRACKS_FILE = OUTPUT_DIR / "not_found_tracks.csv"
PLAYLIST_FILE = OUTPUT_DIR / "MyPythonPlaylist.wpl"
LOG_FILE = LOG_DIR / "lastfm_music_getter.log"


def setup_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)