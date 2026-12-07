# 02 · Taksonomi, Profil ve Eşleştirme

Sistemin kalbi şu fikir: **bir yapımı ve bir izleyiciyi aynı ölçekle tarif et.** Yapım için
"bu eksende nerede duruyor", kullanıcı için "bu eksende nerede olmayı seviyor". Aynı ölçek,
hem eşleştirmeyi basit hem de her kararı açıklanabilir yapıyor.

Kaynak kod: `engine/sinemagraf/taxonomy.py`

## 1. Deneyim eksenleri (0.0 – 1.0)

| Eksen | 0.0 | 1.0 | Neden var |
|---|---|---|---|
| `tempo` | yavaş işleyen | yüksek tempolu | En sık yarıda bırakma sebebi |
| `ton` | aydınlık ve umutlu | karanlık atmosferli | StoryGraph'ın "mood"u |
| `odak` | olay örgüsü odaklı | karakter odaklı | Plot-driven / character-driven |
| `karmasiklik` | kafa yormayan | düşündürücü ve katmanlı | Zihinsel yük toleransı |
| `duygu` | duygusal açıdan mesafeli | duygusal olarak yoğun | |
| `gerilim` | rahat izlenen | gerilimli | |
| `mizah` | ciddi tonlu | esprili | |
| `gerceklik` | fantastik | gerçekçi | |
| `belirsizlik` | net biten | açık uçlu biten | "Sonu tatmin etmedi" şikâyetinin kaynağı |
| `ahlak` | iyi-kötü ayrımı net | gri, anti-kahraman | Karakter tipine yakınlık |

## 2. Rahatsızlık unsurları (yapımda 0-1 yoğunluk, kullanıcıda 0-1 hassasiyet)

`mantik_bosluklari`, `uzatilmis_dram`, `yavas_acilis`, `sert_siddet`, `kotu_final`, `klise`,
`romantik_yan_hikaye`

Eksenlerden farkı: eksenler "ne kadar" sorusunu, bunlar "bu bende çalışmaz" sorusunu yanıtlar.
Hassasiyeti yüksek bir kullanıcı, yoğunluğu yüksek bir yapımla karşılaşınca ceza + açık uyarı oluşur.

## 3. Ruh halleri

karanlık, umut verici, gergin, duygusal, düşündürücü, melankolik, eğlenceli, rahatlatıcı, gizemli,
ilham verici, romantik, macera dolu. Puana küçük bir bonus verir; asıl işlevi gelecekteki
"bu akşam modum şu" özelliğidir.

## 4. Profil nasıl oluşuyor

Her eksen için ağırlıklı bir ortalama tutuluyor. Üç kaynaktan sinyal geliyor, hepsi aynı mekanizmayla
işleniyor:

| Kaynak | Örnek | Etki |
|---|---|---|
| Kayıt soruları | "Durmadan bir şey olmalı" | tempo → 0.9 hedefine güçlü sinyal, tempo önemi ↑, yavaş açılış hassasiyeti ↑ |
| Beğenilen yapım | *True Detective* | Yapımın 10 ekseni de profile eklenir |
| Beğenilmeyen yapım | *La Casa de Papel* | Belirgin uçlarından uzaklaşılır, yoğun rahatsızlık unsurlarına hafif hassasiyet |
| İzleme sonrası | "Kafamı fazla karıştırdı" | karmaşıklık tercihi aşağı çekilir |

**Önem (importance)** üç şeyden türetiliyor:
- *Uçta olma:* Tercih 0.5'ten ne kadar uzak? (Hep yavaş yapımlar seçiyorsa tempo onun için önemli.)
- *Tutarlılık:* Sinyaller birbirine yakın mı? (Hem çok hızlı hem çok yavaş şeyler seviyorsa tempo belirleyici değil.)
- *Güven:* Kaç sinyal var?
- Artı kullanıcının açıkça söylediği tercihler ("sonun net olması şart").

Bu sayede sistem "sen tempoya önem veriyorsun ama atmosfer senin için fark etmiyor" diyebiliyor.

## 5. Eşleştirme formülü

```
benzerlik(eksen)  = 1 - |kullanıcı_tercihi - yapım_değeri|
ham_puan          = Σ önem × benzerlik / Σ önem
                    - min(0.25, 0.18 × Σ hassasiyet × yoğunluk)     # rahatsızlık cezası
                    + 0.05 × ruh_hali_örtüşmesi                     # küçük bonus
uyum_%            = (ham_puan - 0.45) / 0.5 → 1-99 aralığına sıkıştırılır
```

| Uyum | Karar | Kullanıcıya gösterilen |
|---|---|---|
| ≥ 75 | `izle` | Tam sana göre |
| 55-74 | `dene` | Bir şans ver (artı ve eksiler birlikte) |
| < 55 | `izleme` | Sana göre değil + yarıda bırakma ihtimali |

**Gerekçeler**, önemi yüksek ve benzerliği yüksek eksenlerden; **uyarılar**, önemi yüksek ve benzerliği
düşük eksenlerden + tetiklenen rahatsızlık unsurlarından otomatik üretiliyor. Yani her cümle sayısal bir
karara dayanıyor; yapay zekâ "uyduramıyor".

**Yarıda bırakma (DNF) riski** = genel uyumsuzluk + (kullanıcı yapımdan daha hızlı tempo istiyorsa) tempo
farkı + yavaş açılış hassasiyeti. Bu, gerçek kullanıcı verisi geldiğinde öğrenilen bir modelle
değiştirilecek ilk parça.

## 6. Arketipler (Sinema Karakter Karnesi)

| Arketip | Merkezi |
|---|---|
| Bulmaca Avcısı | yüksek karmaşıklık, açık uçlu son, gerilim |
| Karanlık Taraf Kaşifi | karanlık ton, gri karakterler |
| Duygu Arkeoloğu | karakter odağı, duygusal yoğunluk, gerçekçilik |
| Adrenalin Avcısı | yüksek tempo, gerilim, olay odağı |
| Keyif Ustası | mizah, aydınlık ton, düşük gerilim |
| Dünyalar Gezgini | fantastik evrenler |
| Sessiz Şair | yavaş tempo, karakter odağı, açık uçlu son |

Kullanıcıya bir birincil + bir ikincil arketip gösterilir. Bunlar paylaşım için tasarlanmış etiketlerdir;
eşleştirmede kullanılmazlar (eşleştirme her zaman ham eksenlerle yapılır).

## 7. Neden önce "kural tabanlı" motor?

- **Soğuk başlangıç:** İlk gün elimizde hiç kullanıcı verisi yok; işbirlikçi filtreleme çalışmaz.
  Eksen tabanlı motor ilk kullanıcıdan itibaren çalışır.
- **Açıklanabilirlik:** Her öneri, hangi eksen yüzünden yapıldığını söyleyebiliyor. Bu ürünün
  vaadi.
- **Maliyet:** Öneri hesaplamak yapay zekâ çağrısı gerektirmiyor; kullanıcı başına maliyet ~0.
- **Geçiş yolu:** Veri biriktikçe (geri bildirimler = etiketli veri) aynı eksenler üzerine
  öğrenen bir model eklenir; kural motoru açıklama katmanı olarak kalır.
