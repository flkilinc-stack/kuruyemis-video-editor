# 04 · Mimari, Maliyet ve Yol Haritası

## Genel mimari

```
 ┌──────────────┐     ┌────────────────────────────────────────────┐
 │ Mobil uygulama│────▶│ API (FastAPI)                               │
 │ (React Native │◀────│  /onboarding  /oneriler  /izleyeyim-mi      │
 │  / Expo)      │     │  /geri-bildirim  /karne                     │
 └──────┬───────┘     │        │                                    │
        │ push         │        ▼                                    │
        │              │  Eşleştirme motoru (engine/sinemagraf)      │
 ┌──────┴───────┐     │  saf Python, yapay zekâ çağrısı YOK          │
 │ FCM / APNs    │◀────│                                              │
 └──────────────┘     └───────┬───────────────────────┬────────────┘
                              │                       │
                      ┌───────▼───────┐       ┌───────▼────────────┐
                      │ PostgreSQL     │       │ Haftalık zamanlayıcı│
                      │ kullanıcı,     │       │ (cron) → bildirim   │
                      │ profil, yapım  │       └────────────────────┘
                      └───────▲───────┘
                              │ etiketler (yapım başına bir kez)
                 ┌────────────┴─────────────────────────┐
                 │ Katalog hattı (arka planda)            │
                 │ TMDB → yeni yapımlar → Claude ile      │
                 │ etiketleme (Batch) → insan kontrolü    │
                 │ → topluluk oylarıyla düzeltme          │
                 └──────────────────────────────────────┘
```

**Kritik tasarım kararı:** Yapay zekâ *yapımları* etiketlemek için kullanılıyor, *kullanıcı başına*
değil. Etiketler bir kez üretilip saklanıyor; öneri, profil ve "izleyeyim mi?" hesapları
milisaniyeler süren ve maliyetsiz deterministik kodla yapılıyor. Bu, kullanıcı sayısı büyüdükçe
maliyetin büyümediği anlamına gelir.

## Veri tabanını nasıl dolduracağız? (Google AI'ın sorduğu soru)

**Cevap: Karma model — yapay zekâ ile başlat, toplulukla düzelt.**

1. **Metadata:** TMDB API'den yapım adı, yıl, tür, özet, afiş, platform bilgisi
   (TMDB'nin "watch providers" verisi JustWatch kaynaklı ve atıf ister). *Ticari kullanım için TMDB
   ve JustWatch lisans koşulları ayrıca kontrol edilmeli.*
2. **Yapay zekâ etiketleme:** `engine/sinemagraf/tagger.py` — Claude'a yapımı verir, 10 eksen +
   7 rahatsızlık unsuru + ruh hallerini JSON şemasına uygun olarak döndürtür. Model emin değilse
   `emin_degilim: true` işaretler; bunlar insan kontrolüne düşer.
3. **İnsan kontrolü:** En popüler ilk 500 yapım elle gözden geçirilir (öneri trafiğinin büyük
   kısmı bunlara gidecek).
4. **Topluluk düzeltmesi:** İzleme sonrası geri bildirim aynı zamanda etiket verisidir. "Sıkıcıydı"
   diyenlerin oranı yüksekse yapımın `yavas_acilis` değeri yukarı çekilir. İsteğe bağlı mini anket:
   "Bu dizi sence ne kadar karanlıktı?" (StoryGraph'ın yaptığı gibi).

## Maliyet tahmini (yapay zekâ)

Varsayım: yapım başına ~1.000 girdi + ~1.000 çıktı token'ı (düşünme dahil, `effort: low`).
Fiyatlar 1M token başına, Kasım 2026 liste fiyatları.

| Model | Yapım başına | 20.000 yapım | Batch API ile (%50) |
|---|---|---|---|
| Claude Opus 5.5 ($4 / $20) | ~$0.024 | ~$480 | ~$240 |
| Claude Sonnet 5.5 ($2 / $10) | ~$0.012 | ~$240 | ~$120 |
| Claude Haiku 5.5 ($0.10 / $0.50) | ~$0.0006 | ~$12 | ~$6 |

Öneri: İlk 500 popüler yapımı Opus ile etiketle (en çok görülecek olanlar, kalite kritik), uzun
kuyruğu kalite karşılaştırması yaptıktan sonra daha ucuz modelle. Bu tek seferlik bir maliyet;
sonrasında yalnızca yeni çıkan yapımlar etiketlenir (ayda birkaç yüz).

**Kullanıcı başına yapay zekâ maliyeti:** Temel ürün için sıfır. İsteğe bağlı olarak haftalık
bildirim metnini yapay zekâya kişiselleştirtmek istenirse, küçük modelle kullanıcı başına ayda
bir sentin çok altında kalır.

## Önerilen teknoloji

| Katman | Seçim | Neden |
|---|---|---|
| Mobil | React Native + Expo | Tek kod tabanı iOS + Android, hızlı prototip |
| API | Python FastAPI | Motor zaten Python |
| Veri tabanı | PostgreSQL (Supabase ile başlanabilir) | Kimlik doğrulama + DB hazır gelir |
| Bildirim | Expo Push → FCM/APNs | |
| Zamanlayıcı | Haftalık cron (kullanıcının yerel saatine göre, ör. Cuma 19:00) | |
| Yapay zekâ | Claude API (Anthropic SDK) | Yapılandırılmış JSON çıktısı |

## Veri modeli (ilk taslak)

```
kullanicilar      (id, ad, eposta, dil, bildirim_saati, olusturma)
profiller         (kullanici_id, axes_json, flag_sensitivity_json, moods_json, guncelleme)
yapimlar          (id, tmdb_id, ad, yil, tip, turler[], v[10], flags_json, moods[],
                   etiket_kaynagi: ai|insan|topluluk, etiket_surumu)
etkilesimler      (id, kullanici_id, yapim_id, tip: begeni|begenmeme|geri_bildirim|izleyeyim_mi,
                   deger, zaman)
bildirimler       (id, kullanici_id, yapim_id, uyum, gonderim, acildi_mi, izlendi_mi)
```

`etkilesimler` tablosu ürünün en değerli varlığı: hem profil güncellemeleri hem gelecekteki
öğrenen model hem de etiket düzeltmeleri bu tablodan beslenecek.

## Gizlilik (KVKK / GDPR)

Uygulama bir **kişilik profili** çıkarıyor; bu hassas algılanır. Baştan:
- Açık rıza metni ve profilin ne için kullanıldığının sade açıklaması.
- "Profilimi göster / indir / sil" butonları.
- Profil verisi reklam ya da üçüncü tarafla paylaşılmaz — bu bir pazarlama vaadi de olabilir.
- Uygulama psikolojik teşhis iddiasında bulunmaz; arketipler eğlence amaçlı etiketlerdir.

## Yol haritası

| Faz | Süre (tahmini) | Çıktı |
|---|---|---|
| **0. Hazırlık** ✅ | — | Ürün dokümanları, taksonomi, çalışan öneri motoru, tıklanabilir prototip (bu klasör) |
| **1. Doğrulama** | 2-3 hafta | Prototipi 20-30 kişiye denet: öneriler isabetli mi? Arketip ekranı paylaşılıyor mu? Landing page + bekleme listesi |
| **2. Katalog** | 2-3 hafta | TMDB entegrasyonu, en popüler 1.000 yapımın yapay zekâ ile etiketlenmesi, ilk 300'ün elle kontrolü |
| **3. MVP** | 6-8 hafta | Mobil uygulama (MVP kapsamı: bkz. 01), API, haftalık bildirim |
| **4. Kapalı beta** | 4 hafta | 200-500 kullanıcı, metriklerin ölçülmesi, eşik ve ağırlıkların ayarlanması |
| **5. Lansman + Premium** | — | Abonelik, arkadaş uyumu, ruh haline göre anlık öneri |

## Açık sorular (karar bekleyenler)

1. Kesin uygulama adı ve marka kontrolü.
2. İlk pazar sadece Türkiye mi, baştan iki dilli mi?
3. Kodlamayı kim yapacak: kendin mi, bir geliştirici/ajans mı, yoksa adım adım burada mı ilerleyelim?
4. TMDB/JustWatch ticari lisans koşulları (veya alternatif veri kaynağı).
5. Ücretsiz/premium sınırı nerede çizilecek?
