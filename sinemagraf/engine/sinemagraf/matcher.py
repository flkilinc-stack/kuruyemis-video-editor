"""Eşleştirme motoru: uyum yüzdesi, gerekçeler, "Sana Göre Değil" kalkanı ve haftalık öneriler."""

from __future__ import annotations

from dataclasses import dataclass, field

from .catalog import Catalog, Title
from .profile import UserProfile
from .taxonomy import AXIS_BY_KEY, AXIS_KEYS, FLAG_BY_KEY, clamp

# Uyum yüzdesinin eşikleri
IZLE = 75        # "Tam sana göre"
DENE = 55        # "Bir şans ver"
                 # altı: "Sana göre değil"


@dataclass
class Match:
    title: Title
    score: int                       # 0-100 uyum yüzdesi
    verdict: str                     # "izle" | "dene" | "izleme"
    reasons: list[str] = field(default_factory=list)   # neden uygun
    warnings: list[str] = field(default_factory=list)  # neden uygun değil
    dnf_risk: int = 0                # yarıda bırakma ihtimali (%)

    @property
    def verdict_label(self) -> str:
        return {"izle": "Tam sana göre", "dene": "Bir şans ver", "izleme": "Sana göre değil"}[self.verdict]


def describe(axis: str, value: float) -> str:
    a = AXIS_BY_KEY[axis]
    if value >= 0.65:
        return a.high
    if value <= 0.35:
        return a.low
    return f"{a.label.lower()} açısından dengeli"


def _raw(profile: UserProfile, title: Title) -> tuple[float, dict[str, float], dict[str, float]]:
    sims, imps = {}, {}
    for k in AXIS_KEYS:
        sims[k] = 1 - abs(profile.pref(k) - title.axes[k])
        imps[k] = profile.importance(k)
    weighted = sum(imps[k] * sims[k] for k in AXIS_KEYS) / sum(imps.values())

    penalty = sum(profile.sensitivity(f) * i for f, i in title.flags.items())
    penalty = min(0.25, 0.18 * penalty)

    total_mood = sum(profile.moods.values()) or 1.0
    mood_bonus = 0.05 * sum(profile.moods.get(m, 0.0) for m in title.moods) / total_mood

    return weighted - penalty + mood_bonus, sims, imps


def score(profile: UserProfile, title: Title) -> Match:
    raw, sims, imps = _raw(profile, title)
    # Benzerlikler doğal olarak 0.5-0.95 aralığına yığılır; yüzdeyi bu aralığa yay.
    # %0 ve %100 güven vermez; 1-99 aralığında tut.
    pct = round(clamp(100 * (raw - 0.45) / 0.5, 1, 99))

    verdict = "izle" if pct >= IZLE else "dene" if pct >= DENE else "izleme"

    # Gerekçeler önce kullanıcının belirgin (uçta duran) zevklerinden seçilir;
    # "dengeli" bir tercih yalnızca başka gerekçe yoksa tek başına kullanılır.
    reasons: list[str] = []
    candidates = [k for k in sorted(AXIS_KEYS, key=lambda k: imps[k] * sims[k], reverse=True)
                  if imps[k] >= 0.45 and sims[k] >= 0.8]
    distinct = [k for k in candidates if abs(profile.pref(k) - 0.5) >= 0.15]
    for k in (distinct or candidates[:1])[:3]:
        mine, its = describe(k, profile.pref(k)), describe(k, title.axes[k])
        tail = "bu yapım da tam öyle" if mine == its else f"bu yapım {its}"
        reasons.append(f"{mine[0].upper() + mine[1:]} yapımları seviyorsun; {tail}.")

    warnings: list[str] = []
    for k in sorted(AXIS_KEYS, key=lambda k: imps[k] * (1 - sims[k]), reverse=True):
        if imps[k] >= 0.45 and sims[k] <= 0.6 and len(warnings) < 3:
            warnings.append(f"Sen {describe(k, profile.pref(k))} yapımları seviyorsun ama bu yapım {describe(k, title.axes[k])}.")
    for f, intensity in sorted(title.flags.items(), key=lambda x: -x[1] * profile.sensitivity(x[0])):
        if profile.sensitivity(f) >= 0.5 and intensity >= 0.5:
            warnings.append(f"Dikkat: {FLAG_BY_KEY[f].warning}.")

    # Yarıda bırakma riski: genel uyumsuzluk + tempo/yavaş açılış uyumsuzluğu
    slow_gap = max(0.0, profile.pref("tempo") - title.axes["tempo"]) * profile.importance("tempo")
    slow_flag = title.flags.get("yavas_acilis", 0.0) * profile.sensitivity("yavas_acilis")
    dnf = round(100 * clamp(0.08 + (1 - pct / 100) * 0.7 + 0.5 * slow_gap + 0.25 * slow_flag))

    return Match(title, pct, verdict, reasons, warnings, dnf)


def should_i_watch(profile: UserProfile, title: Title) -> str:
    """'Bunu izleyeyim mi?' sorusuna insan diliyle cevap."""
    m = score(profile, title)
    lines = [f"{title.ad} — %{m.score} uyum · {m.verdict_label}"]
    if m.verdict == "izle":
        lines += [f"✓ {r}" for r in m.reasons]
        if m.warnings:
            lines.append(f"Küçük not: {m.warnings[0]}")
    elif m.verdict == "dene":
        lines += [f"✓ {r}" for r in m.reasons[:2]]
        lines += [f"✗ {w}" for w in m.warnings[:2]]
        lines.append(f"İlk bölümde/yarım saatte bırakma ihtimalin: %{m.dnf_risk}.")
    else:
        lines += [f"✗ {w}" for w in m.warnings]
        lines.append(f"%{m.dnf_risk} ihtimalle yarıda bırakırsın. Vaktini harcama.")
    return "\n".join(lines)


def recommend(profile: UserProfile, catalog: Catalog, n: int = 5, tip: str | None = None,
              diversity: float = 0.08) -> list[Match]:
    """İzlenmemiş yapımlardan en uyumlu n tanesi; aynı türlerin tekrarını hafifçe cezalandırır."""
    pool = [score(profile, t) for t in catalog
            if t.id not in profile.seen and (tip is None or t.tip == tip)]
    pool.sort(key=lambda m: m.score, reverse=True)
    chosen: list[Match] = []
    genre_count: dict[str, int] = {}
    while pool and len(chosen) < n:
        best = max(pool, key=lambda m: m.score - 100 * diversity * sum(genre_count.get(g, 0) for g in m.title.turler))
        pool.remove(best)
        chosen.append(best)
        for g in best.title.turler:
            genre_count[g] = genre_count.get(g, 0) + 1
    chosen.sort(key=lambda m: m.score, reverse=True)
    return chosen


def weekly_notification(profile: UserProfile, catalog: Catalog) -> dict | None:
    """Haftalık bildirim: tek, gerekçeli, nokta atışı öneri."""
    picks = recommend(profile, catalog, n=1)
    if not picks or picks[0].verdict == "izleme":
        return None
    m = picks[0]
    why = m.reasons[0] if m.reasons else "Profilinle güçlü bir uyum yakaladık."
    kind = "dizisi" if m.title.tip == "dizi" else "filmi"
    return {
        "baslik": f"Bu haftanın {kind}: {m.title.ad} · %{m.score} uyum",
        "govde": f"{why} Bu yüzden {m.title.ad} bu hafta tam senlik.",
        "yapim_id": m.title.id,
        "uyum": m.score,
    }
