from dataclasses import dataclass
from typing import Literal, override


@dataclass(slots=True)
class PlayResult:
    name: str
    button: Literal[4, 5, 6, 8]
    pattern: Literal["NORMAL", "HARD", "MAXIMUM", "SC"]
    score: float
    max_combo: bool
    composer: str | None = None
    dlc: str | None = None

    @override
    def __str__(self) -> str:
        return f"{self.name} {self.button}B {self.pattern}: {self.score:.2f}%{" +MC" * self.max_combo}"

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
