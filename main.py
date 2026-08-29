import csv
from music_index import build_or_update_index, load_index, search_songs


# 1. let's load our loved tracks from the file
with open(r'C:\Users\Alexey\Downloads\loved_tracks.csv', mode='r', encoding='utf-8') as file:
    reader = csv.reader(file, delimiter=';')
    loved_tracks = [track for track in reader]
   # print(*loved_tracks)

# 2. Let's create index (or update index if already exists)
build_or_update_index("C:/Music/")

# 3. Let's load the index_file
index = load_index("data/music_index.pkl")

# 4. Save the results
result = search_songs(index, loved_tracks)
with open('data/found_tracks.csv', 'w', encoding='utf-8-sig', newline='') as output:
    writer = csv.writer(output, delimiter=';')
    writer.writerows(row for row in result.items())

