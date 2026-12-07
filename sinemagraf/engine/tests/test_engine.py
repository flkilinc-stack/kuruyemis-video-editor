import pytest

from sinemagraf import Catalog, UserProfile, character_card, load_onboarding, recommend, score
from sinemagraf.taxonomy import AXIS_KEYS, FEEDBACK


@pytest.fixture(scope="module")
def catalog():
    return Catalog.load()


@pytest.fixture(scope="module")
def questions():
    return load_onboarding()


def fast_user(catalog, questions):
    u = UserProfile("hizli")
    u.apply_onboarding(questions, {"tempo": "c", "rahatsizlik": ["yavas", "mantik"], "son": "a", "kalan_his": "b"})
    for t in ["the-dark-knight", "mad-max-fury-road"]:
        u.add_liked(catalog.get(t))
    return u


def slow_user(catalog, questions):
    u = UserProfile("yavas")
    u.apply_onboarding(questions, {"tempo": "a", "son": "c", "atmosfer": "a", "karakter": "c"})
    for t in ["true-detective-s1", "the-leftovers", "kis-uykusu"]:
        u.add_liked(catalog.get(t))
    return u


def test_catalog_is_valid(catalog):
    assert len(catalog) >= 40
    for t in catalog:
        assert set(t.axes) == set(AXIS_KEYS)
        assert all(0.0 <= v <= 1.0 for v in t.axes.values())
        assert all(0.0 <= v <= 1.0 for v in t.flags.values())


def test_onboarding_options_reference_known_keys(questions):
    from sinemagraf.taxonomy import FLAG_KEYS
    for q in questions:
        for o in q["secenekler"]:
            assert set(o.get("axes", {})) <= set(AXIS_KEYS)
            assert set(o.get("importance", {})) <= set(AXIS_KEYS)
            assert set(o.get("flags", {})) <= set(FLAG_KEYS)


def test_onboarding_moves_preferences(questions):
    u = UserProfile("x")
    u.apply_onboarding(questions, {"tempo": "c"})
    assert u.pref("tempo") > 0.7
    assert u.importance("tempo") > UserProfile("y").importance("tempo")


def test_shield_warns_fast_user_about_slow_film(catalog, questions):
    m = score(fast_user(catalog, questions), catalog.get("kis-uykusu"))
    assert m.verdict == "izleme"
    assert m.dnf_risk >= 70
    assert any("yavaş" in w for w in m.warnings)


def test_same_film_fits_slow_user(catalog, questions):
    m = score(slow_user(catalog, questions), catalog.get("bir-baskadir"))
    assert m.verdict == "izle"
    assert m.reasons


def test_scores_are_bounded(catalog, questions):
    for u in (fast_user(catalog, questions), slow_user(catalog, questions)):
        for t in catalog:
            assert 1 <= score(u, t).score <= 99


def test_recommend_skips_seen_and_is_sorted(catalog, questions):
    u = slow_user(catalog, questions)
    recs = recommend(u, catalog, n=5)
    assert len(recs) == 5
    assert not {m.title.id for m in recs} & u.seen
    assert [m.score for m in recs] == sorted((m.score for m in recs), reverse=True)


def test_flag_sensitivity_lowers_score(catalog, questions):
    title = catalog.get("money-heist")  # mantık boşlukları yoğun
    plain = UserProfile("a")
    picky = UserProfile("b")
    picky.apply_onboarding(questions, {"rahatsizlik": ["mantik"]})
    assert score(picky, title).score < score(plain, title).score


@pytest.mark.parametrize("fb", list(FEEDBACK))
def test_every_feedback_is_accepted(catalog, fb):
    u = UserProfile("fb")
    u.apply_feedback(catalog.get("dark"), fb)
    assert "dark" in u.seen


def test_feedback_shifts_profile(catalog):
    u = UserProfile("fb")
    for t in ["dark", "inception", "arrival"]:
        u.add_liked(catalog.get(t))
    before = u.pref("karmasiklik")
    u.apply_feedback(catalog.get("dark"), "kafa_karistirdi")
    assert u.pref("karmasiklik") < before


def test_profile_roundtrip(catalog, questions):
    u = slow_user(catalog, questions)
    clone = UserProfile.from_dict(u.to_dict())
    t = catalog.get("mr-robot")
    assert score(clone, t).score == score(u, t).score


def test_character_card(catalog, questions):
    card = character_card(slow_user(catalog, questions), catalog)
    assert card["arketip"]["ad"]
    assert card["istatistik"]["begenilen_sayisi"] == 3
    assert card["istatistik"]["yavas_oran"] >= 66


def test_tagger_output_conversion():
    from sinemagraf.tagger import output_schema, to_title
    schema = output_schema()
    assert set(schema["properties"]["axes"]["required"]) == set(AXIS_KEYS)
    fake = {
        "axes": {k: 1.3 if k == "tempo" else 0.4 for k in AXIS_KEYS},
        "flags": {"klise": 0.7, "sert_siddet": 0.05},
        "moods": ["gergin", "uydurma"], "turler": ["gerilim"], "gerekce": "x", "emin_degilim": False,
    }
    t = to_title("Kış Uykusu", 2014, "film", fake)
    assert t.id == "kis-uykusu"
    assert t.axes["tempo"] == 1.0
    assert t.flags == {"klise": 0.7}
    assert t.moods == ["gergin"]
