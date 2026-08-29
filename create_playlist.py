import csv
import xml.sax.saxutils as saxutils
import subprocess



def escape_path(path: str) -> str:
    """escape characters for XML."""
    return saxutils.escape(path)


def create_wpl_playlist(playlist_path, music_files):
    """
    Create WPL-playlist for Windows Media Player.

    playlist_path: full path to store .wpl file
    music_files: list of full paths to music files
    """
    # mandatory xml template of wpl file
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

    # Generate the list of tags <media> for each song
    media_entries = []
    for file_path in music_files:
        # Escape the &,',",<,> symbols to avoid invalid XML generating
        safe_path = escape_path(file_path)
        media_entries.append(f'<media src="{safe_path}"/>')

    # Let's build the final xml by adding the processed media files there
    final_xml = wpl_content.format(
        count=len(music_files),
        media_entries='\n'.join(media_entries)
    )

    # write it into the file
    with open(playlist_path, 'w', encoding='utf-8') as file:
        file.write(final_xml)

    print(f"✅ Плейлист создан: {playlist_path}")


def run_playlist(music_files: list, wmp_path: str = r"C:\Program Files\Windows Media Player\wmplayer.exe") -> None:
    # args (program with songs)
    cmd = [wmp_path] + music_files

    # 1. Способ: Запуск без указания рабочей папки
    subprocess.Popen(cmd, shell=False)


if __name__ == "__main__":
    with open('data/found_tracks.csv', 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, delimiter=';')
        my_songs = [row[1] for row in reader]

        # Путь, куда сохраним плейлист

        create_wpl_playlist('data/MyPythonPlaylist.wpl', my_songs)
