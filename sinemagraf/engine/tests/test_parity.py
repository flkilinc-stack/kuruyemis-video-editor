"""Tarayıcı prototipindeki engine.js, Python motoruyla aynı puanları vermeli."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from sinemagraf import Catalog, UserProfile, load_onboarding, recommend, score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "prototype"))

SCENARIOS = [
    {"answers": {"tempo": "c", "rahatsizlik": ["yavas", "mantik"], "son": "a", "kalan_his": "b"},
     "liked": ["the-dark-knight", "mad-max-fury-road"], "disliked": [], "feedback": []},
    {"answers": {"tempo": "a", "son": "c", "atmosfer": "a", "karakter": "c", "rahatsizlik": ["klise", "romantik"]},
     "liked": ["true-detective-s1", "the-leftovers"], "disliked": ["money-heist"],
     "feedback": [["dark", "kafa_karistirdi"], ["arrival", "tam_benlik"], ["severance", "sikiciydi"]]},
    {"answers": {"cuma_aksami": "a", "atmosfer": "c", "dunya": "c"}, "liked": ["amelie"], "disliked": [],
     "feedback": [["the-office", "begendim"], ["fargo", "fazla_karanlik"]]},
]


@pytest.mark.skipif(shutil.which("node") is None, reason="node yok")
def test_js_engine_matches_python():
    from build import export_data

    catalog, questions = Catalog.load(), load_onboarding()
    expected = []
    for sc in SCENARIOS:
        u = UserProfile("p")
        u.apply_onboarding(questions, sc["answers"])
        for t in sc["liked"]:
            u.add_liked(catalog.get(t))
        for t in sc["disliked"]:
            u.add_disliked(catalog.get(t))
        for t, fb in sc["feedback"]:
            u.apply_feedback(catalog.get(t), fb)
        expected.append({
            "scores": {t.id: [score(u, t).score, score(u, t).dnf_risk, score(u, t).verdict] for t in catalog},
            "recs": [m.title.id for m in recommend(u, catalog, n=5)],
            "reasons": score(u, catalog.get("sherlock")).reasons + score(u, catalog.get("sherlock")).warnings,
        })

    js = r"""
const { createEngine } = require(process.argv[process.argv.length - 1]);
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const E = createEngine(input.data);
const out = input.scenarios.map(sc => {
  const p = E.newProfile();
  for (const [q, c] of Object.entries(sc.answers)) E.applyAnswer(p, q, c);
  sc.liked.forEach(id => E.addLiked(p, E.byId[id]));
  sc.disliked.forEach(id => E.addDisliked(p, E.byId[id]));
  sc.feedback.forEach(([id, fb]) => E.feedback(p, E.byId[id], fb));
  const scores = {};
  for (const t of E.titles) { const m = E.score(p, t); scores[t.id] = [m.score, m.dnf, m.verdict]; }
  const s = E.score(p, E.byId['sherlock']);
  return { scores, recs: E.recommend(p, 5).map(m => m.title.id), reasons: [...s.reasons, ...s.warnings] };
});
console.log(JSON.stringify(out));
"""
    payload = json.dumps({"data": export_data(), "scenarios": SCENARIOS})
    res = subprocess.run(["node", "-e", js, str(ROOT / "prototype" / "engine.js")],
                         input=payload, capture_output=True, text=True, check=True)
    got = json.loads(res.stdout)
    for e, g in zip(expected, got):
        for tid, (sc, dnf, verdict) in e["scores"].items():
            gs, gd, gv = g["scores"][tid]
            assert abs(gs - sc) <= 1 and abs(gd - dnf) <= 1, (tid, e["scores"][tid], g["scores"][tid])
        assert e["recs"] == g["recs"]
        assert e["reasons"] == g["reasons"]
