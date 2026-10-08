from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Track:
    artist: str
    song: str


@dataclass(frozen=True, slots=True)
class IndexedTrack(Track):
    size: int
    mtime_ns: int
