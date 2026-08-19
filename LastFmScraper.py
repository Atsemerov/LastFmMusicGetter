import requests
import csv
import time
import os
from dotenv import load_dotenv

# подгружает переменные из .env
load_dotenv()

def get_loved_tracks(username: str, api_key: str, limit: int = 50, page: int = 2) -> dict:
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

def get_tracks_info(data: dict) -> list:
    result = []
    try:
        tracks = data.get("lovedtracks", {}).get("track", [])
        print(f"Найдено треков: {len(tracks)}")
        for track in tracks:
            result.append((track["artist"]['name'].strip(), track['name'].strip()))
    except requests.exceptions.RequestException as e:
        print(f"Ошибка запроса: {e}")
    return result



def add_tracks_to_file(data, filename='total_tracks.csv', mode='a') -> None:
    with open(filename, mode=mode, encoding='utf-8', newline='') as out:
        writer = csv.writer(out, delimiter=';', lineterminator='\r\n')
       # writer.writerow(['artist', 'name'])
        writer.writerows(data)


def get_total_pages(username: str, api_key: str, limit: int = 50) -> int:
    data = get_loved_tracks(username, api_key, limit=limit, page=1)
    total = int(data.get("lovedtracks", {}).get("@attr", {}).get("totalPages", 0))
    return total




if __name__ == '__main__':

    API_KEY = os.getenv('API_KEY')

    if not API_KEY:
        raise ValueError("API_KEY не установлен!")
    username = "DEIMOSnumber1"

    total_pages = get_total_pages(username, API_KEY)

    for i in range(1, total_pages + 1):
        try:
            raw_data = get_loved_tracks(username, api_key=API_KEY, page=i)
            time.sleep(2)
            processed_data = get_tracks_info(raw_data)
            add_tracks_to_file(processed_data, mode='a')
        except IndexError:
            print(f'не существует такой страницы: {i}')
        except requests.exceptions.RequestException as e:
            print(f"Ошибка запроса: {e}")
        except Exception as e:
            print(e)
