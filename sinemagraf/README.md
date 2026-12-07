# Sinemagraf — film ve dizi dünyasının StoryGraph'ı

> Çalışma adı. Türlere değil, **kişinin karakterine ve izleme deneyimine** bakarak öneri yapan,
> neden önerdiğini açıklayan ve gerektiğinde **"bunu izleme"** diyen uygulama.

Bu klasör projenin **hazırlık fazıdır**: ürün tanımı, taksonomi, çalışan bir öneri motoru ve
tıklanabilir bir prototip.

## İçindekiler

| Yol | Ne var |
|---|---|
| [`docs/01-urun-vizyonu.md`](docs/01-urun-vizyonu.md) | Problem, çözüm, rakipler, MVP kapsamı, metrikler, gelir modeli |
| [`docs/02-taksonomi-ve-profil.md`](docs/02-taksonomi-ve-profil.md) | 10 deneyim ekseni, rahatsızlık unsurları, profil ve eşleştirme formülü, arketipler |
| [`docs/03-onboarding.md`](docs/03-onboarding.md) | 2 dakikalık ilk kayıt akışı ve 8 senaryo sorusu |
| [`docs/04-mimari-ve-yol-haritasi.md`](docs/04-mimari-ve-yol-haritasi.md) | Teknik mimari, veri tabanını doldurma stratejisi, yapay zekâ maliyeti, KVKK, yol haritası, açık sorular |
| `engine/` | Python öneri motoru (bağımlılıksız) + testler |
| `engine/data/katalog.json` | 45 yapımlık tohum katalog (etiketler elle verilmiş tahminlerdir) |
| `engine/data/onboarding.json` | Kayıt soruları ve her cevabın profile etkisi |
| `engine/sinemagraf/tagger.py` | Yeni yapımları Claude ile otomatik etiketleme |
| `prototype/` | Tek dosyalık, tarayıcıda çalışan tıklanabilir prototip |

## Çalıştırma

```bash
cd engine
python demo.py              # iki örnek kullanıcı: profil, öneriler, "izleyeyim mi?", geri bildirim
python -m pytest -q         # testler (JS prototipiyle Python motorunun aynı sonucu verdiği dahil)

# Prototip: prototype/index.html dosyasını tarayıcıda aç.
# Veri ya da motor değişirse yeniden derle:
python ../prototype/build.py

# Yapay zekâ ile yeni yapım etiketleme (pip install anthropic gerekir)
ant auth login              # ya da ANTHROPIC_API_KEY
python -m sinemagraf.tagger "Kurtlar Vadisi" 2003 dizi
```

## Motorun dört işi

1. **Profil** (`profile.py`): kayıt cevapları + sevilen/sevilmeyen yapımlar + izleme sonrası
   geri bildirimlerden her eksen için *tercih* ve *önem* çıkarır.
2. **Eşleştirme** (`matcher.score`): uyum yüzdesi, gerekçeler, uyarılar, yarıda bırakma riski.
3. **Öneri ve bildirim** (`matcher.recommend`, `weekly_notification`): çeşitlilik gözeten sıralama,
   haftalık tek gerekçeli bildirim.
4. **Karne** (`report.character_card`): arketip ("Sessiz Şair", "Bulmaca Avcısı"…) ve istatistikler.

Öneriler yapay zekâ çağrısı yapmadan hesaplanır; yapay zekâ yalnızca kataloğa yeni yapım eklerken,
yapım başına bir kez kullanılır. Ayrıntı: `docs/04`.
