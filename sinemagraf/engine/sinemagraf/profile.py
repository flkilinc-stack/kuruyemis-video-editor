"""Kullanıcının sinema karakter profili.

Profil her eksen için üç şey tutar:
  * tercih (pref): kullanıcının o eksende sevdiği nokta (0-1)
  * önem (importance): o eksenin kullanıcı için ne kadar belirleyici olduğu (0-1)
  * kanıt: tercihin kaç sinyale dayandığı (güven)

Sinyaller üç kaynaktan gelir: ilk kayıt soruları, beğenilen/beğenilmeyen yapımlar
ve izleme sonrası duygusal geri bildirimler. Hepsi aynı mekanizmayla
(ağırlıklı ortalama) işlenir, bu yüzden profil her geri bildirimde güncellenir.
"""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field

from .catalog import Title
from .taxonomy import AXIS_KEYS, FLAG_KEYS, FEEDBACK, clamp

PRIOR_WEIGHT = 0.3  # hiç sinyal yokken eksen 0.5'te, düşük güvenle başlar


@dataclass
class AxisStats:
    w: float = PRIOR_WEIGHT
    wv: float = PRIOR_WEIGHT * 0.5
    wv2: float = PRIOR_WEIGHT * 0.25
    explicit_importance: float = 0.0

    def add(self, target: float, weight: float) -> None:
        target = clamp(target)
        self.w += weight
        self.wv += weight * target
        self.wv2 += weight * target * target

    @property
    def pref(self) -> float:
        return self.wv / self.w

    @property
    def spread(self) -> float:
        var = self.wv2 / self.w - self.pref ** 2
        return math.sqrt(max(0.0, var))

    @property
    def confidence(self) -> float:
        return clamp((self.w - PRIOR_WEIGHT) / 3.0)

    @property
    def importance(self) -> float:
        extremity = abs(self.pref - 0.5) * 2
        consistency = clamp(1 - self.spread * 2.5)
        derived = 0.7 * self.confidence * max(extremity, 0.3) * consistency
        return clamp(0.2 + derived + self.explicit_importance)


@dataclass
class UserProfile:
    user_id: str
    axes: dict[str, AxisStats] = field(default_factory=lambda: {k: AxisStats() for k in AXIS_KEYS})
    flag_sensitivity: dict[str, float] = field(default_factory=dict)
    moods: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    seen: set[str] = field(default_factory=set)
    liked: list[str] = field(default_factory=list)
    disliked: list[str] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)

    # ---- okuma ---------------------------------------------------------
    def pref(self, axis: str) -> float:
        return self.axes[axis].pref

    def importance(self, axis: str) -> float:
        return self.axes[axis].importance

    def sensitivity(self, flag: str) -> float:
        return self.flag_sensitivity.get(flag, 0.0)

    @property
    def signal_count(self) -> int:
        return len(self.history)

    # ---- sinyal ekleme --------------------------------------------------
    def _raise_flag(self, flag: str, level: float) -> None:
        if flag not in FLAG_KEYS:
            raise ValueError(f"bilinmeyen rahatsızlık etiketi: {flag}")
        # Hassasiyet yalnızca artar; azaltmak için kullanıcı ayarlardan değiştirir.
        self.flag_sensitivity[flag] = clamp(max(self.flag_sensitivity.get(flag, 0.0), level))

    def apply_onboarding(self, questions: list[dict], answers: dict[str, list[str] | str]) -> None:
        """answers: {soru_id: secenek_id veya [secenek_id, ...]}"""
        by_id = {q["id"]: q for q in questions}
        for qid, choice in answers.items():
            q = by_id[qid]
            choices = choice if isinstance(choice, list) else [choice]
            options = {o["id"]: o for o in q["secenekler"]}
            for cid in choices:
                opt = options[cid]
                for axis, (target, weight) in opt.get("axes", {}).items():
                    self.axes[axis].add(target, weight)
                for axis, delta in opt.get("importance", {}).items():
                    st = self.axes[axis]
                    st.explicit_importance = clamp(st.explicit_importance + delta, 0.0, 0.5)
                for flag, level in opt.get("flags", {}).items():
                    self._raise_flag(flag, level)
                for mood in opt.get("moods", []):
                    self.moods[mood] += 1.0
            self.history.append({"tip": "onboarding", "soru": qid, "cevap": choices})

    def add_liked(self, title: Title, weight: float = 1.0) -> None:
        for axis, v in title.axes.items():
            self.axes[axis].add(v, weight)
        for mood in title.moods:
            self.moods[mood] += 0.5 * weight
        self.seen.add(title.id)
        if title.id not in self.liked:
            self.liked.append(title.id)
        self.history.append({"tip": "begeni", "yapim": title.id, "agirlik": weight})

    def add_disliked(self, title: Title, weight: float = 0.6) -> None:
        """Beğenilmeyen yapımın belirgin uçlarından uzaklaş."""
        for axis, v in title.axes.items():
            if abs(v - 0.5) >= 0.25:
                away = 0.5 - math.copysign(0.25, v - 0.5)
                self.axes[axis].add(away, weight)
        # Yoğun rahatsızlık unsurları muhtemelen sebeplerden biri: hafif hassasiyet.
        for flag, intensity in title.flags.items():
            if intensity >= 0.6:
                self._raise_flag(flag, min(0.5, self.sensitivity(flag) + 0.2))
        self.seen.add(title.id)
        if title.id not in self.disliked:
            self.disliked.append(title.id)
        self.history.append({"tip": "begenmeme", "yapim": title.id})

    def apply_feedback(self, title: Title, feedback: str) -> None:
        """İzleme sonrası duygusal geri bildirimi profile işle."""
        if feedback not in FEEDBACK:
            raise ValueError(f"bilinmeyen geri bildirim: {feedback}")
        a = title.axes
        if feedback == "tam_benlik":
            self.add_liked(title, 1.5)
        elif feedback == "begendim":
            self.add_liked(title, 1.0)
        elif feedback == "idare_eder":
            self.add_liked(title, 0.2)
        elif feedback == "sikiciydi":
            self.axes["tempo"].add(a["tempo"] + 0.3, 0.8)
            self._raise_flag("yavas_acilis", min(1.0, self.sensitivity("yavas_acilis") + 0.25))
            self.add_disliked(title, 0.3)
        elif feedback == "sonu_tatmin_etmedi":
            self.axes["belirsizlik"].add(a["belirsizlik"] - 0.3, 0.8)
            self._raise_flag("kotu_final", min(1.0, self.sensitivity("kotu_final") + 0.3))
        elif feedback == "fazla_karanlik":
            self.axes["ton"].add(a["ton"] - 0.3, 1.5)
            self._raise_flag("sert_siddet", min(1.0, self.sensitivity("sert_siddet") + 0.15))
        elif feedback == "kafa_karistirdi":
            self.axes["karmasiklik"].add(a["karmasiklik"] - 0.3, 1.5)
        elif feedback == "yarida_biraktim":
            self.add_disliked(title, 0.8)
        self.seen.add(title.id)
        self.history.append({"tip": "geri_bildirim", "yapim": title.id, "geri_bildirim": feedback})

    # ---- saklama --------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "axes": {k: vars(s).copy() for k, s in self.axes.items()},
            "flag_sensitivity": dict(self.flag_sensitivity),
            "moods": dict(self.moods),
            "seen": sorted(self.seen),
            "liked": list(self.liked),
            "disliked": list(self.disliked),
            "history": list(self.history),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "UserProfile":
        p = cls(user_id=d["user_id"])
        for k, s in d["axes"].items():
            p.axes[k] = AxisStats(**s)
        p.flag_sensitivity = dict(d.get("flag_sensitivity", {}))
        p.moods = defaultdict(float, d.get("moods", {}))
        p.seen = set(d.get("seen", []))
        p.liked = list(d.get("liked", []))
        p.disliked = list(d.get("disliked", []))
        p.history = list(d.get("history", []))
        return p
