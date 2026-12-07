"""Sinemagraf taksonomisi: bir yapımı ve bir izleyiciyi aynı eksenlerde tarif eder.

Her eksen 0.0 ile 1.0 arasında bir değerdir. Yapım için "bu yapım bu eksende
nerede duruyor", kullanıcı için "bu kişi bu eksende nerede olmayı seviyor"
anlamına gelir. Aynı ölçeği kullanmak eşleştirmeyi basit ve açıklanabilir yapar.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Axis:
    key: str
    label: str
    low: str   # 0.0 ucunun sıfatı
    high: str  # 1.0 ucunun sıfatı


AXES: tuple[Axis, ...] = (
    # low/high, "… yapımları seviyorsun" ve "bu yapım …" kalıplarına oturacak sıfatlardır.
    Axis("tempo", "Tempo", "yavaş işleyen", "yüksek tempolu"),
    Axis("ton", "Atmosfer", "aydınlık ve umutlu", "karanlık atmosferli"),
    Axis("odak", "Odak", "olay örgüsü odaklı", "karakter odaklı"),
    Axis("karmasiklik", "Zihinsel yük", "kafa yormayan", "düşündürücü ve katmanlı"),
    Axis("duygu", "Duygusal yoğunluk", "duygusal açıdan mesafeli", "duygusal olarak yoğun"),
    Axis("gerilim", "Gerilim", "rahat izlenen", "gerilimli"),
    Axis("mizah", "Mizah", "ciddi tonlu", "esprili"),
    Axis("gerceklik", "Gerçeklik", "fantastik", "gerçekçi"),
    Axis("belirsizlik", "Final", "net biten", "açık uçlu biten"),
    Axis("ahlak", "Karakter ahlakı", "iyi-kötü ayrımı net", "gri, anti-kahraman karakterli"),
)

AXIS_KEYS: tuple[str, ...] = tuple(a.key for a in AXES)
AXIS_BY_KEY: dict[str, Axis] = {a.key: a for a in AXES}


@dataclass(frozen=True)
class Flag:
    """Kullanıcının rahatsız olabileceği unsur. Yapımda 0-1 arası yoğunluk."""

    key: str
    label: str
    warning: str  # "Sana Göre Değil" uyarısında kullanılan cümle


FLAGS: tuple[Flag, ...] = (
    Flag("mantik_bosluklari", "Mantık boşlukları", "senaryoda mantık boşlukları sık"),
    Flag("uzatilmis_dram", "Uzatılmış dram", "dram gereğinden fazla uzatılıyor"),
    Flag("yavas_acilis", "Yavaş açılış", "ilk bölümler/ilk yarım saat çok yavaş açılıyor"),
    Flag("sert_siddet", "Sert şiddet", "yoğun ve grafik şiddet içeriyor"),
    Flag("kotu_final", "Tatminsiz final", "finali izleyicilerin çoğunu tatmin etmiyor"),
    Flag("klise", "Klişe", "bolca klişeye yaslanıyor"),
    Flag("romantik_yan_hikaye", "Ağır romantik yan hikâye", "romantik yan hikâye öne çıkıyor"),
)

FLAG_KEYS: tuple[str, ...] = tuple(f.key for f in FLAGS)
FLAG_BY_KEY: dict[str, Flag] = {f.key: f for f in FLAGS}

MOODS: tuple[str, ...] = (
    "karanlık", "umut verici", "gergin", "duygusal", "düşündürücü", "melankolik",
    "eğlenceli", "rahatlatıcı", "gizemli", "ilham verici", "romantik", "macera dolu",
)

# Geri bildirim etiketleri: izledikten sonra kullanıcıya sorulur.
FEEDBACK = {
    "tam_benlik": "Tam benlikti",
    "begendim": "Beğendim",
    "idare_eder": "İdare eder",
    "sikiciydi": "Sıkıcıydı",
    "sonu_tatmin_etmedi": "Sonu tatmin etmedi",
    "fazla_karanlik": "Fazla karanlıktı",
    "kafa_karistirdi": "Kafamı fazla karıştırdı",
    "yarida_biraktim": "Yarıda bıraktım",
}


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))
