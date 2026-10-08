# LastFmMusicGetter

A Python application for collecting Last.fm loved tracks and matching them with local music files.

## Features

* Fetch loved tracks from Last.fm.
* Build and update an index of local MP3 files.
* Match loved tracks with local music files.
* Save found and not-found tracks to CSV files.
* Generate a Windows Media Player playlist.
* Launch the generated playlist in Windows Media Player.

## Requirements

* Python 3.11 or newer
* Windows Media Player
* A Last.fm account with an API key

## Installation

Clone the repository and navigate to the project directory:

```bash
git clone https://github.com/Atsemerov/LastFmMusicGetter.git
cd LastFmMusicGetter
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the project:

```powershell
pip install .
```

## Configuration

Create a `.env` file in the project root:

```dotenv
API_KEY=your_lastfm_api_key
LASTFM_USERNAME=your_lastfm_username
MUSIC_DIR=C:/Music
```

### Last.fm API key

The application requires a Last.fm API key to access your loved tracks.

You can obtain an API key from your Last.fm account.

### Music directory

`MUSIC_DIR` specifies the directory containing your local MP3 files.

The default value is:

```text
C:/Music
```

If your music library is stored elsewhere, set `MUSIC_DIR` to the appropriate path.

## Usage

The application provides several commands for different stages of the workflow.

### Fetch loved tracks from Last.fm

```powershell
lastfm-music-getter scrape
```

Fetches your loved tracks from Last.fm and saves them locally.

### Build or update the music index

```powershell
lastfm-music-getter index
```

Scans the configured music directory and creates or updates the local music index.

To rebuild the index from scratch:

```powershell
lastfm-music-getter index --force-reindex
```

### Prepare the playlist

```powershell
lastfm-music-getter playlist
```

Matches your Last.fm loved tracks with local music files and creates a Windows Media Player playlist.

### Play the playlist

```powershell
lastfm-music-getter play
```

Opens the generated playlist in Windows Media Player.

### Complete workflow

A typical workflow is:

```powershell
lastfm-music-getter scrape
lastfm-music-getter index
lastfm-music-getter playlist
lastfm-music-getter play
```

## Output

The application stores generated data in the following directories:

* `data/` — cached Last.fm tracks and the local music index.
* `output/` — matched tracks, unmatched tracks, and the generated playlist.
* `logs/` — application log files.

The main generated files are:

| File                           | Description                                       |
| ------------------------------ | ------------------------------------------------- |
| `data/loved_tracks.csv`        | Loved tracks fetched from Last.fm                 |
| `data/music_index.pkl`         | Local index of music files                        |
| `output/found_tracks.csv`      | Loved tracks found in the local music library     |
| `output/not_found_tracks.csv`  | Loved tracks not found in the local music library |
| `output/MyPythonPlaylist.wpl`  | Windows Media Player playlist                     |
| `logs/lastfm_music_getter.log` | Application log                                   |

## Development

Install the project with development dependencies:

```powershell
pip install -e ".[dev]"
```

Run the test suite:

```powershell
pytest
```

Run static type checking:

```powershell
pyright --project pyrightconfig.json
```

Run linting:

```powershell
ruff check .
```
