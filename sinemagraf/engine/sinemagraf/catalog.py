"""Yapım (film/dizi) modeli ve katalog yükleme."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .taxonomy import AXIS_KEYS, FLAG_KEYS

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@dataclass
class Title:
    id: str
    ad: str
    yil: int
    tip: str  # "film" | "dizi"
    turler: list[str]
    axes: dict[str, float]
    flags: dict[str, float] = field(default_factory=dict)
    moods: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "Title":
        v = d["v"]
        if len(v) != len(AXIS_KEYS):
            raise ValueError(f"{d['id']}: {len(AXIS_KEYS)} eksen bekleniyordu, {len(v)} geldi")
        unknown = set(d.get("flags", {})) - set(FLAG_KEYS)
        if unknown:
            raise ValueError(f"{d['id']}: bilinmeyen rahatsızlık etiketi {unknown}")
        return cls(
            id=d["id"],
            ad=d["ad"],
            yil=d["yil"],
            tip=d["tip"],
            turler=list(d.get("turler", [])),
            axes=dict(zip(AXIS_KEYS, (float(x) for x in v))),
            flags={k: float(x) for k, x in d.get("flags", {}).items()},
            moods=list(d.get("moods", [])),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "ad": self.ad,
            "yil": self.yil,
            "tip": self.tip,
            "turler": self.turler,
            "v": [self.axes[k] for k in AXIS_KEYS],
            "flags": self.flags,
            "moods": self.moods,
        }


class Catalog:
    def __init__(self, titles: list[Title]):
        self.titles = titles
        self.by_id = {t.id: t for t in titles}

    def __iter__(self):
        return iter(self.titles)

    def __len__(self):
        return len(self.titles)

    def get(self, title_id: str) -> Title:
        return self.by_id[title_id]

    def search(self, query: str) -> list[Title]:
        q = query.casefold().strip()
        return [t for t in self.titles if q in t.ad.casefold() or q in t.id]

    @classmethod
    def load(cls, path: Path | None = None) -> "Catalog":
        path = path or DATA_DIR / "katalog.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls([Title.from_dict(d) for d in data["yapimlar"]])


def load_onboarding(path: Path | None = None) -> list[dict]:
    path = path or DATA_DIR / "onboarding.json"
    return json.loads(path.read_text(encoding="utf-8"))["sorular"]
