import os
import pickle
import time
from mutagen.easyid3 import EasyID3
from functools import wraps


def timer(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        end = time.perf_counter()
        elapsed = end - start
        print(f'{func.__name__} took {elapsed // 60:.2f} minutes, {elapsed % 60:.2f} seconds')
        return result

    return wrapper


# def fix_encoding(text: str) -> str:
#     """Исправляет битую кодировку для кириллицы."""
#     if not text:
#         return text
#     if any(ord(c) > 127 for c in text.lower()):
#         try:
#             return text.encode('Latin1').decode('cp1251')
#         except Exception:
#             pass
#     return text


def normalize(text: str) -> str:
    """bring the text (artist and song) to the unified form"""
   # text = fix_encoding(text)
    text = ' '.join(text.strip().lower().split())
    return text


def get_song_metadata(file_path: str) -> tuple[str, str] | None:
    """ read MP-3 tags """
    if not os.path.exists(file_path):
        return None
    try:
        audio = EasyID3(file_path)
        artist = audio.get('artist', ['Unknown'])[0]
        title = audio.get('title', ['Unknown'])[0]

        # fix the encoding if needed
        # artist = fix_encoding(artist)
        # title = fix_encoding(title)
        return artist, title
    except Exception:
        return None


@timer
def build_or_update_index(music_root: str, index_path: str = "data/music_index.pkl"):
    """builds the index for all the songs in storage and serializes it into pickle format"""

    # 1. Check if index exists already

    if os.path.exists(index_path):
        with open(index_path, 'rb') as f:
            index = pickle.load(f)
    else:
        index = {}

    # 2. add all the paths already existing in the index file to see further, if we need to get metadata of the song or not
    existing_paths = set(index.values())
    print(f"📁 Already indexed: {len(existing_paths)}")

    # 3. Go recursively along all the music files and update index with only new paths
    new_files_count = 0
    errors = 0

    for root, _, files in os.walk(music_root):
        for file in files:
            if not file.lower().endswith('.mp3'):
                continue

            file_path = os.path.normpath(os.path.join(root, file))

            # if file path already in the index file, pass
            if file_path in existing_paths:
                continue

            try:
                metadata = get_song_metadata(file_path)

                if metadata is None:
                    errors += 1
                    continue
                # normalize the tags
                artist, title = metadata
                artist = normalize(artist)
                title = normalize(title)

                key = (artist, title)

                if key not in index:
                    index[key] = file_path
                    new_files_count += 1

            except Exception:
                errors += 1

    # 4. Save the updated index
    with open(index_path, 'wb') as pkl_file:
        pickle.dump(index, pkl_file)

    print(f"✅ Added new files: {new_files_count}")
    print(f"❌ errors: {errors}")
    print(f"💾 Index saved: {len(index)} records")
    return index


def load_index(index_path: str = "data/music_index.pkl"):
    """loads the index from pickle-file."""
    with open(index_path, 'rb') as f:
        return pickle.load(f)


def search_songs(index, songs: list):
    """Searches the song by normalized paths."""
    result = {}
    not_found = []
    for artist, title in songs:
        key = (normalize(artist), normalize(title))
        if key in index:
            result[(artist, title)] = index[key]
        else:
            not_found.append((artist, title))
    print(f"☑ Найдено песен: {len(result)}")
    print(f"❌ Песни не найдены: {len(not_found)}")
    for song in not_found:
        print(song)
    return result
