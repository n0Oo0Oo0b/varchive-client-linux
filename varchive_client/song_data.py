import json
import logging
import os
from pathlib import Path

import polars as pl
import requests

logger = logging.getLogger(__name__)

_data: pl.DataFrame | None = None
_ignore_cache = False

SONGS_JSON_URL = "https://v-archive.net/db/v2/songs.json"

cache_base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
SONGS_JSON_CACHE = cache_base / "varchive_client" / "songs.json"
SONGS_JSON_CACHE.parent.mkdir(parents=True, exist_ok=True)


def ignore_cached_song_data(ignore_cache: bool = True) -> None:
    global _data, _ignore_cache

    _ignore_cache = ignore_cache
    _data = None
    logger.debug("Song data cache ignore set to %s", ignore_cache)


def get_song_data(use_cached: bool = True) -> pl.DataFrame:
    global _data

    if _data is not None:
        logger.debug("Using in-memory song data cache")
        return _data

    if use_cached and not _ignore_cache and SONGS_JSON_CACHE.exists():
        logger.info("Loading songs.json from file: %s", SONGS_JSON_CACHE)
        with open(SONGS_JSON_CACHE) as f:
            raw = json.load(f)
        _data = pl.from_dicts(raw)
    else:
        logger.info("Requesting songs.json file from v-archive.net")
        raw = requests.get(SONGS_JSON_URL).json()
        SONGS_JSON_CACHE.parent.mkdir(exist_ok=True)
        with open(SONGS_JSON_CACHE, "w") as f:
            json.dump(raw, f)
        logger.info("Cached songs.json at %s", SONGS_JSON_CACHE)
        _data = pl.from_dicts(raw)

    logger.info("Songs.json successfully loaded with %d row(s)", len(_data))

    return _data
