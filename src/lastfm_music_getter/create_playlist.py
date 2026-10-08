import logging
import subprocess
from pathlib import Path
from xml.sax import saxutils

logger = logging.getLogger(__name__)

def escape_path(path: str | Path) -> str:
    return saxutils.escape(str(path))


def create_wpl_playlist(playlist_path: str | Path, music_files: list[Path]) -> None:
    wpl_content = """<?wpl version="1.0"?>
<smil>
    <head>
        <meta name="Generator" content="Python Script"/>
        <meta name="ItemCount" content="{count}"/>
    </head>
    <body>
        <seq>
{media_entries}
        </seq>
    </body>
</smil>"""

    media_entries = []
    for file_path in music_files:
        safe_path = escape_path(file_path)
        media_entries.append(f'<media src="{safe_path}"/>')

    final_xml = wpl_content.format(
        count=len(music_files),
        media_entries='\n'.join(media_entries)
    )

    with open(playlist_path, 'w', encoding='utf-8') as file:
        file.write(final_xml)

    logger.info(f"✅ Playlist created: {playlist_path}")


def run_playlist(playlist_path: str | Path, wmp_path: str = r"C:\Program Files\Windows Media Player\wmplayer.exe") -> None:
    subprocess.Popen(
        [wmp_path, str(playlist_path)],
        shell=False,
    )
