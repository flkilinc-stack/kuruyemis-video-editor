"""Prototipi derler: Python motorundaki veriyi ve engine.js'i template.html içine gömer.

    python prototype/build.py      →  prototype/index.html (tek dosya, internetsiz çalışır)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "engine"))

from sinemagraf import Catalog, load_onboarding  # noqa: E402
from sinemagraf.report import ARCHETYPES  # noqa: E402
from sinemagraf.taxonomy import AXES, FEEDBACK, FLAGS  # noqa: E402


def export_data() -> dict:
    return {
        "axes": [{"key": a.key, "label": a.label, "low": a.low, "high": a.high} for a in AXES],
        "flags": [{"key": f.key, "label": f.label, "warning": f.warning} for f in FLAGS],
        "feedback": FEEDBACK,
        "titles": [t.to_dict() for t in Catalog.load()],
        "questions": load_onboarding(),
        "archetypes": [{"key": a.key, "ad": a.ad, "tarif": a.tarif, "merkez": a.merkez} for a in ARCHETYPES],
    }


def main() -> None:
    data = export_data()
    template = (HERE / "template.html").read_text(encoding="utf-8")
    engine = (HERE / "engine.js").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = template.replace("/*@@DATA@@*/", f"const DATA = {payload};").replace("/*@@ENGINE@@*/", engine)
    (HERE / "index.html").write_text(html, encoding="utf-8")
    print(f"index.html yazıldı ({len(html) // 1024} KB)")


if __name__ == "__main__":
    main()
