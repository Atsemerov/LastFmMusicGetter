import requests
import csv
import time
import os
from dotenv import load_dotenv


def get_loved_tracks(username: str, api_key: str, limit: int = 50, page: int = 2) -> dict:
    """function returns json data with loved tracks info for LastFm User"""
    url = "http://ws.audioscrobbler.com/2.0/"
    params = {
        "method": "user.getLovedTracks",
        "user": username,
        "api_key": api_key,
        "format": "json",
        "limit": limit,
        "page": page
    }

    response = requests.get(url, params=params)
    response.raise_for_status()
    return response.json()

def get_tracks_info(dataset: dict) -> list:
    """for dataset retrieved extract the result list with (artist, song)"""
    result = []
    try:
        tracks = dataset.get("lovedtracks", {}).get("track", [])
        print(f"Найдено треков: {len(tracks)}")
        for track in tracks:
            result.append((track["artist"]['name'].strip(), track['name'].strip()))
    except (KeyError, ValueError) as error:
        print(f"Ошибка извлечения данных: {error}")
    return result



def add_tracks_to_file(dataset, filename='loved_tracks.csv', mode='a') -> None:
    """create or update file with loved tracks info, the mode is set to 'a', because file iteratively is updated for each of page"""
    with open(filename, mode=mode, encoding='utf-8', newline='') as out:
        writer = csv.writer(out, delimiter=';', lineterminator='\r\n')
        writer.writerows(dataset)


def get_total_pages(dataset: dict) -> int:
    """retrieve the amount of pages with loved tracks from dataset"""
    total = int(dataset.get("lovedtracks", {}).get("@attr", {}).get("totalPages", 0))
    return total




if __name__ == '__main__':

    # load environment variables from .env file
    load_dotenv()

    API_KEY = os.getenv('API_KEY')

    if not API_KEY:
        raise ValueError("API_KEY not found!")

    # retrieve the first page with loved tracks data just to get the info with total amount of pages
    data = get_loved_tracks(username='DEIMOSnumber1', api_key=API_KEY, limit=50, page=1)
    total_pages = get_total_pages(data)

    for i in range(1, total_pages + 1):
        try:
            raw_data = get_loved_tracks(username='DEIMOSnumber1', api_key=API_KEY, page=i)
            time.sleep(2)
            processed_data = get_tracks_info(raw_data)
            add_tracks_to_file(processed_data, mode='a')
        except IndexError:
            print(f'не существует такой страницы: {i}')
        except requests.exceptions.RequestException as e:
            print(f"Ошибка запроса: {e}")
        except Exception as e:
            print(e)
