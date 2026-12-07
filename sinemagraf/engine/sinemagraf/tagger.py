"""Yapay zekâ ile otomatik etiketleme: bir film/dizinin taksonomi değerlerini Claude'a çıkarttırır.

Kullanım (Anthropic SDK gerekir:  pip install anthropic):

    ant auth login        # ya da ANTHROPIC_API_KEY ortam değişkeni
    python -m sinemagraf.tagger "Dark" 2017 dizi
    python -m sinemagraf.tagger "Kış Uykusu" 2014 film --ozet "Kapadokya'da emekli bir oyuncu..."

Etiketler tek seferlik üretilir ve veritabanında saklanır; kullanıcı başına değil
yapım başına maliyet doğar. Binlerce yapımı toplu etiketlemek için aynı istekleri
Message Batches API ile göndermek maliyeti yarıya indirir (bkz. docs/04-mimari.md).
"""

from __future__ import annotations

import argparse
import json
import os
import re

from .catalog import Title
from .taxonomy import AXES, AXIS_KEYS, FLAGS, FLAG_KEYS, MOODS, clamp

MODEL = os.environ.get("SINEMAGRAF_TAGGER_MODEL", "claude-opus-5-5")

SYSTEM_PROMPT = (
    "Sen deneyimli bir film ve dizi eleştirmenisin. Görevin, verilen yapımı izleyici "
    "deneyimi açısından sabit eksenlerde puanlamak. Puanlar tür etiketi değil, izleyicinin "
    "yaşadığı deneyimi anlatır: tempo, atmosfer, karakter/olay odağı, zihinsel yük, final "
    "yapısı gibi. Yapımı tanımıyorsan ya da emin değilsen 'emin_degilim' alanını true yap "
    "ve tahminlerini orta değerlere yakın tut; uydurma.\n\n"
    "Eksenler (0.0 ile 1.0 arası):\n"
    + "\n".join(f"- {a.key}: 0.0 = {a.low}, 1.0 = {a.high}" for a in AXES)
    + "\n\nRahatsız edici unsurlar (0.0 = yok, 1.0 = çok yoğun):\n"
    + "\n".join(f"- {f.key}: {f.label}" for f in FLAGS)
    + "\n\nRuh hali etiketlerinden en uygun 1-3 tanesini seç. 'gerekce' alanına "
    "puanlarını açıklayan, spoiler içermeyen 2-3 Türkçe cümle yaz."
)


def output_schema() -> dict:
    num = {"type": "number"}
    return {
        "type": "object",
        "properties": {
            "axes": {"type": "object", "properties": {k: num for k in AXIS_KEYS},
                     "required": list(AXIS_KEYS), "additionalProperties": False},
            "flags": {"type": "object", "properties": {k: num for k in FLAG_KEYS},
                      "required": list(FLAG_KEYS), "additionalProperties": False},
            "moods": {"type": "array", "items": {"type": "string", "enum": list(MOODS)}},
            "turler": {"type": "array", "items": {"type": "string"}},
            "gerekce": {"type": "string"},
            "emin_degilim": {"type": "boolean"},
        },
        "required": ["axes", "flags", "moods", "turler", "gerekce", "emin_degilim"],
        "additionalProperties": False,
    }


def slugify(text: str) -> str:
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return re.sub(r"[^a-z0-9]+", "-", text.translate(table).lower()).strip("-")


def to_title(name: str, year: int, tip: str, data: dict) -> Title:
    """Model çıktısını doğrulanmış bir Title'a çevirir (değerler 0-1'e kırpılır)."""
    return Title(
        id=slugify(name),
        ad=name,
        yil=year,
        tip=tip,
        turler=list(data.get("turler", []))[:3],
        axes={k: round(clamp(float(data["axes"][k])), 2) for k in AXIS_KEYS},
        # Önemsiz (0.2 altı) rahatsızlık değerlerini saklamaya gerek yok.
        flags={k: round(clamp(float(v)), 2) for k, v in data["flags"].items()
               if k in FLAG_KEYS and float(v) >= 0.2},
        moods=[m for m in data.get("moods", []) if m in MOODS][:3],
    )


def tag_title(name: str, year: int, tip: str, synopsis: str | None = None) -> tuple[Title, dict]:
    import anthropic  # isteğe bağlı bağımlılık

    client = anthropic.Anthropic()
    user = f"Yapım: {name} ({year}, {tip})"
    if synopsis:
        user += f"\nKısa özet: {synopsis}"

    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user}],
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": output_schema()}},
        # Nadir güvenlik reddinde istek otomatik olarak uygun bir modelle yeniden çalışır.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"Model etiketlemeyi reddetti: {response.stop_details}")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Çıktı yarıda kesildi; max_tokens değerini artırın.")
    text = next(b.text for b in response.content if b.type == "text")
    data = json.loads(text)
    return to_title(name, year, tip, data), data


def main() -> None:
    ap = argparse.ArgumentParser(description="Bir yapımı yapay zekâ ile etiketle")
    ap.add_argument("ad")
    ap.add_argument("yil", type=int)
    ap.add_argument("tip", choices=["film", "dizi"])
    ap.add_argument("--ozet", default=None)
    args = ap.parse_args()
    title, raw = tag_title(args.ad, args.yil, args.tip, args.ozet)
    print(json.dumps(title.to_dict(), ensure_ascii=False))
    print(f"\nGerekçe: {raw['gerekce']}")
    if raw["emin_degilim"]:
        print("UYARI: Model bu yapımdan emin değil; elle kontrol edin.")


if __name__ == "__main__":
    main()
