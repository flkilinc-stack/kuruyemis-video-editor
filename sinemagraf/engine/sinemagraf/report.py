"""Sinema Karakter Karnesi: arketip + izleme alışkanlıklarının özeti."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .catalog import Catalog
from .matcher import describe
from .profile import UserProfile
from .taxonomy import AXIS_KEYS, FLAG_BY_KEY


@dataclass(frozen=True)
class Archetype:
    key: str
    ad: str
    tarif: str
    # eksen -> hedef değer; arketipin "merkezi"
    merkez: dict[str, float]


ARCHETYPES: tuple[Archetype, ...] = (
    Archetype("bulmaca", "Bulmaca Avcısı",
              "Seni zorlayan, katmanlı ve sonunda kafanda soru işaretleri bırakan hikâyeleri seviyorsun.",
              {"karmasiklik": 0.9, "belirsizlik": 0.7, "gerilim": 0.6}),
    Archetype("karanlik", "Karanlık Taraf Kaşifi",
              "Gri karakterlere, ahlaki ikilemlere ve ağır atmosfere çekiliyorsun.",
              {"ton": 0.9, "ahlak": 0.9, "gerilim": 0.7}),
    Archetype("duygu", "Duygu Arkeoloğu",
              "Senin için olay değil insan önemli; karakterin iç dünyasına inen hikâyeler seni yakalıyor.",
              {"odak": 0.9, "duygu": 0.9, "gerceklik": 0.8}),
    Archetype("adrenalin", "Adrenalin Avcısı",
              "Temposu düşmeyen, nefes aldırmayan yapımlar senin alanın.",
              {"tempo": 0.9, "gerilim": 0.85, "odak": 0.3}),
    Archetype("keyif", "Keyif Ustası",
              "Sinema senin için iyi hissetmek demek: mizah, sıcaklık ve umut.",
              {"mizah": 0.85, "ton": 0.15, "gerilim": 0.15}),
    Archetype("gezgin", "Dünyalar Gezgini",
              "Gerçeklikten kopup bambaşka evrenlere yolculuk etmeyi seviyorsun.",
              {"gerceklik": 0.15, "karmasiklik": 0.6, "ton": 0.5}),
    Archetype("sair", "Sessiz Şair",
              "Yavaş, sabırlı ve atmosferik yapımlarda başkalarının kaçırdığı detayları yakalıyorsun.",
              {"tempo": 0.15, "odak": 0.9, "belirsizlik": 0.7}),
)


def archetype_scores(profile: UserProfile) -> list[tuple[Archetype, float]]:
    out = []
    for a in ARCHETYPES:
        total_w = 0.0
        acc = 0.0
        for axis, target in a.merkez.items():
            w = profile.importance(axis)
            acc += w * (1 - abs(profile.pref(axis) - target))
            total_w += w
        out.append((a, acc / total_w))
    out.sort(key=lambda x: x[1], reverse=True)
    return out


def character_card(profile: UserProfile, catalog: Catalog) -> dict:
    """Kullanıcıya gösterilecek 'Sinema Karakter Karnesi'."""
    ranked = archetype_scores(profile)
    primary, secondary = ranked[0][0], ranked[1][0]

    top_axes = sorted(AXIS_KEYS, key=profile.importance, reverse=True)[:4]
    belirleyiciler = [
        {"eksen": k, "tercih": round(profile.pref(k), 2), "onem": round(profile.importance(k), 2),
         "cumle": describe(k, profile.pref(k))}
        for k in top_axes
    ]

    liked = [catalog.get(i) for i in profile.liked if i in catalog.by_id]
    istatistik = {}
    if liked:
        n = len(liked)
        istatistik = {
            "begenilen_sayisi": n,
            "karanlik_oran": round(100 * sum(t.axes["ton"] >= 0.65 for t in liked) / n),
            "karakter_odakli_oran": round(100 * sum(t.axes["odak"] >= 0.65 for t in liked) / n),
            "yavas_oran": round(100 * sum(t.axes["tempo"] <= 0.35 for t in liked) / n),
            "acik_uclu_oran": round(100 * sum(t.axes["belirsizlik"] >= 0.6 for t in liked) / n),
            "en_sik_ruh_halleri": [m for m, _ in Counter(m for t in liked for m in t.moods).most_common(3)],
            "en_sik_turler": [g for g, _ in Counter(g for t in liked for g in t.turler).most_common(3)],
        }

    hassasiyetler = [FLAG_BY_KEY[f].label for f, s in sorted(profile.flag_sensitivity.items(), key=lambda x: -x[1]) if s >= 0.5]

    return {
        "arketip": {"ad": primary.ad, "tarif": primary.tarif},
        "ikincil_arketip": {"ad": secondary.ad, "tarif": secondary.tarif},
        "belirleyici_eksenler": belirleyiciler,
        "hassasiyetler": hassasiyetler,
        "istatistik": istatistik,
    }
