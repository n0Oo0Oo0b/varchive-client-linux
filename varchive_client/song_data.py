import json
import logging
from pathlib import Path

import polars as pl
import requests

_data: pl.DataFrame | None = None

SONGS_JSON_URL = "https://v-archive.net/db/v2/songs.json"
SONGS_JSON_PATH = Path("data/songs.json")

def get_song_data(use_cached: bool = False, save_file: Path = SONGS_JSON_PATH) -> pl.DataFrame:
    global _data

    if _data is not None:
        return _data

    if use_cached and save_file.exists():
        logging.info(f"Loading songs.json from file: {save_file}")
        with open(save_file) as f:
            raw = json.load(f)
        _data = pl.from_dict(raw)
    else:
        logging.info(f"Requesting songs.json file from v-archive.net")
        raw = requests.get(SONGS_JSON_URL).json()
        save_file.parent.mkdir(exist_ok=True)
        with open(save_file, "w") as f:
            json.dump(raw, f)
        _data = pl.from_dict(raw)

    logging.info("Songs.json successfully loaded")

    return _data
