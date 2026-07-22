from dataclasses import dataclass
import logging
from pathlib import Path
from typing import Literal, override

import polars as pl
import requests

from varchive_client.song_data import get_song_data


logger = logging.getLogger(__name__)


type PatternKind = Literal["NORMAL", "HARD", "MAXIMUM", "SC"]


@dataclass(slots=True)
class AccountAuth:
    user_no: int
    token: str

    @override
    def __repr__(self) -> str:
        return f"AccountAuth(user_no={self.user_no}, token=******)"

    @classmethod
    def from_file(cls, path: Path | str):
        path = Path(path)
        if path.name != "account.txt":
            logger.warning("Creating AccountAuth from file not named account.txt: %s", path)
        logger.debug("Reading account auth from %s", path)
        user_no, token = path.read_text().strip().split()
        logger.info("Loaded account auth for user %s", user_no)
        return cls(int(user_no), token)


@dataclass(slots=True)
class PlayResult:
    name: str
    button: Literal[4, 5, 6, 8]
    pattern: PatternKind
    score: float
    max_combo: bool
    composer: str | None = None
    dlc: str | None = None

    @override
    def __str__(self) -> str:
        return f"[{self.name} {self.button}B {self.pattern}: {self.score:.2f}%{" +MC" * self.max_combo}]"

    def to_dict(self):
        res = {
            "name": self.name,
            "button": self.button,
            "pattern": self.pattern,
            "score": self.score,
            "maxCombo": int(self.max_combo),
        }
        if self.composer is not None:
            res["composer"] = self.composer
        if self.dlc is not None:
            res["dlc"] = self.dlc
        return res

    def validate(self) -> str | None:
        if self.button not in (4, 5, 6, 8):
            return f"Invalid button count: {self.button}"
        if self.pattern not in ["NORMAL", "HARD", "MAXIMUM", "SC"]:
            return f"Invalid pattern: {self.pattern}"
        if not 0 <= self.score <= 100:
            return f"Invalid score: {self.score}"
        matches = get_song_data().filter(
            pl.col("name") == self.name,
            pl.col("composer") == self.composer if self.composer else True,
            pl.col("dlcCode") == self.dlc if self.dlc else True,
        )
        if len(matches) == 0:
            return "No songs match this name/composer/dlc."
        if len(matches) > 1:
            return "Duplicate matches found."
        return None


def submit_result(auth: AccountAuth, result: PlayResult) -> bool:
    url = f"https://v-archive.net/client/open/{auth.user_no}/score"
    headers = {
        "Authorization": auth.token,
        "Content-Type": "application/json",
    }

    logger.info("Submitting score for user %s: %s", auth.user_no, result)
    resp = requests.post(url, headers=headers, json=result.to_dict()).json()

    if not resp.get("success", False):
        logger.warning(
            "Score submission failed for user %s with error %s: %s",
            auth.user_no,
            resp.get("errorCode"),
            resp.get("message"),
        )
        raise ValueError(f"Error submitting score ({resp["errorCode"]}): {resp["message"]}")
    logger.info("Score submission succeeded for user %s; update=%s", auth.user_no, resp["update"])
    return resp["update"]
