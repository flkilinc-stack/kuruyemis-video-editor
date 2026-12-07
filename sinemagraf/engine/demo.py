"""Uçtan uca demo: iki farklı kullanıcı profili, öneriler, 'Bunu izleyeyim mi?' ve karne.

Çalıştırma:  python demo.py
"""

import json

from sinemagraf import (Catalog, UserProfile, character_card, load_onboarding, recommend,
                        should_i_watch, weekly_notification)

catalog = Catalog.load()
questions = load_onboarding()


def show(user: UserProfile, ask: list[str]) -> None:
    print("=" * 70)
    card = character_card(user, catalog)
    print(f"[{user.user_id}] Sinema karakterin: {card['arketip']['ad']} (+ {card['ikincil_arketip']['ad']})")
    print("  " + card["arketip"]["tarif"])
    print("  Belirleyici eksenler:", ", ".join(e["cumle"] for e in card["belirleyici_eksenler"]))
    if card["hassasiyetler"]:
        print("  Hassasiyetler:", ", ".join(card["hassasiyetler"]))
    if card["istatistik"]:
        s = card["istatistik"]
        print(f"  Beğendiğin yapımlar — karanlık: %{s['karanlik_oran']}, karakter odaklı: %{s['karakter_odakli_oran']}")
    print("\n  Önerilerin:")
    for m in recommend(user, catalog, n=5):
        print(f"   %{m.score:>3}  {m.title.ad} ({m.title.tip}) — {m.reasons[0] if m.reasons else ''}")
    note = weekly_notification(user, catalog)
    if note:
        print(f"\n  🔔 {note['baslik']}\n     {note['govde']}")
    for tid in ask:
        print("\n  Bunu izleyeyim mi?\n  " + should_i_watch(user, catalog.get(tid)).replace("\n", "\n  "))


# Kullanıcı 1: hızlı tempo, olay odaklı, mantık hatasına tahammülü yok
ali = UserProfile("ali")
ali.apply_onboarding(questions, {
    "cuma_aksami": "b", "rahatsizlik": ["mantik", "yavas"], "son": "a",
    "karakter": "d", "tempo": "c", "atmosfer": "b", "dunya": "b", "kalan_his": "b",
})
for t in ["the-dark-knight", "mad-max-fury-road", "knives-out"]:
    ali.add_liked(catalog.get(t))
show(ali, ask=["kis-uykusu", "sherlock"])

# Kullanıcı 2: yavaş, karanlık, karakter odaklı, açık uçlu sonlar
zeynep = UserProfile("zeynep")
zeynep.apply_onboarding(questions, {
    "cuma_aksami": "c", "rahatsizlik": ["klise", "romantik"], "son": "c",
    "karakter": "c", "tempo": "a", "atmosfer": "a", "dunya": "a", "kalan_his": "d",
})
for t in ["true-detective-s1", "the-leftovers", "kis-uykusu"]:
    zeynep.add_liked(catalog.get(t))
zeynep.add_disliked(catalog.get("money-heist"))
show(zeynep, ask=["mad-max-fury-road", "money-heist", "bir-baskadir"])

# Geri bildirim döngüsü
print("=" * 70)
print("Zeynep 'Dark'ı izledi ve 'Kafamı fazla karıştırdı' dedi. Profil güncelleniyor...")
before = zeynep.pref("karmasiklik")
zeynep.apply_feedback(catalog.get("dark"), "kafa_karistirdi")
print(f"  karmaşıklık tercihi: {before:.2f} -> {zeynep.pref('karmasiklik'):.2f}")
