# 01 · Ürün Vizyonu

> Çalışma adı: **Sinemagraf**. Kesin ad değil; marka ve alan adı kontrolü yapılmadı.
> Alternatifler: *Sahne*, *İzlegraf*, *Tadım*, *Kadraj*.

## Tek cümlede

Sinemagraf, film ve dizi dünyasının StoryGraph'ı: türlere değil **kişinin karakterine ve izleme
deneyimine** bakarak öneri yapar, neden önerdiğini açıklar ve gerektiğinde **"bunu izleme"** der.

## Problem

1. **Yüzeysel eşleştirme.** Mevcut sistemler "aksiyon sevdin, al sana aksiyon" der. Oysa iki aksiyon
   filmi tamamen farklı deneyimler sunabilir (*John Wick* ile *Kara Şövalye*).
2. **Seçim yorgunluğu.** İnsanlar ne izleyeceğine karar vermek için platformlarda dakikalarca geziniyor,
   sonunda yarıda bıraktıkları bir şey açıyor.
3. **Güvensizlik.** "%98 eşleşme" gibi sayılar açıklama içermediği için kimse ciddiye almıyor.
4. **Elle çözüm.** Bugün bu ihtiyacı karşılamak isteyen kullanıcı ChatGPT/Claude'a kendini uzun uzun
   anlatıyor. Bu çözüm kalıcı değil, bildirim göndermiyor, kendini geliştirmiyor.

## Çözüm: dört temel yapı taşı

| Yapı taşı | Kullanıcıya vaadi | Prototipte karşılığı |
|---|---|---|
| **Derin karakter profili** | "Beni gerçekten tanıyor" | `profile.py` + `onboarding.json` |
| **Gerekçeli öneri ve bildirim** | "Neden önerdiğini anlıyorum" | `matcher.recommend`, `weekly_notification` |
| **"Sana Göre Değil" kalkanı** | "Vaktimi korur" | `matcher.should_i_watch` |
| **Dinamik öğrenme** | "Kullandıkça daha iyi tanıyor" | `profile.apply_feedback` |

Bunlara ek olarak paylaşılabilir **Sinema Karakter Karnesi** (arketip + istatistikler), büyümenin
ana motoru olarak tasarlandı: Spotify Wrapped'in yaptığı gibi insanlar "ben bir *Sessiz Şair*'im"
ekranını paylaşır.

## Hedef kitle

- **Birincil:** 20-40 yaş, haftada 3+ saat dizi/film izleyen, birden fazla platforma abone, "ne izlesem"
  sorusunu sık soran kişiler.
- **İkincil:** Letterboxd/IMDb kullanıcıları — izleme günlüğü tutan ama önerilerden memnun olmayanlar.
- **Pazar sırası:** Türkiye ile başla (Türkçe içerik, yerli yapımlar, rakiplerin zayıf olduğu dil),
  ardından İngilizce.

## Rakipler ve konumlanma

| Uygulama | Ne yapıyor | Eksik olan |
|---|---|---|
| Letterboxd | Film günlüğü, sosyal | Dizi yok, öneri zayıf, psikolojik analiz yok |
| Serializd | Dizi günlüğü | Sadece dizi, kayıt defteri |
| Trakt / Refract / Logged | Her şeyi takip eder | Kayıt defteri olarak kalıyor |
| Taste.io | Kaydırarak zevk profili | Karakter analizi yok, gerekçe yok |
| JustWatch | Nerede izlenir | Kişiselleştirme sığ |
| Platformların kendi önerileri | Kendi kataloğu | Tarafsız değil, "izleme" demez |

**Konumlanma:** "Ne izleyeceğine değil, *neden* seveceğine bakan uygulama."

## MVP kapsamı (ilk sürüm)

Dahil:
1. 2 dakikalık kayıt: 8 senaryo sorusu + sevdiğin 3-5 yapımı seç.
2. Profil ekranı: arketip + belirleyici eksenler + hassasiyetler.
3. Ana ekran: gerekçeli 5 öneri (film/dizi filtresi).
4. "Bunu izleyeyim mi?" araması.
5. İzledikten sonra tek dokunuşla duygusal geri bildirim.
6. Haftalık tek bildirim.
7. Yapımın hangi platformda olduğu bilgisi.

Sonraya kalanlar: sosyal akış, arkadaşla uyum ("bu akşam ikimiz ne izleyelim?"), yorumlar, liste paylaşımı,
topluluk oylamasıyla etiket düzeltme ekranı.

## Başarı metrikleri

| Metrik | Hedef (MVP) | Neden önemli |
|---|---|---|
| Kayıt tamamlama oranı | > %70 | Soru akışı sıkıcı mı? |
| Bildirim tıklama oranı | > %8 | Gerekçeli bildirimin vaadi |
| Öneri isabeti ("Tam benlikti" + "Beğendim") | > %65 | Motorun kalitesi |
| "Sana göre değil" dediğimizi izleyip beğenenler | < %20 | Kalkanın güvenilirliği |
| 4. hafta tutunma | > %25 | Ürün-pazar uyumu |
| Karne paylaşım oranı | > %10 | Organik büyüme |

## Gelir modeli (öneri)

1. **Freemium abonelik** (ana gelir): Ücretsiz — haftalık 1 bildirim, günde 3 "izleyeyim mi?" sorgusu.
   Premium — sınırsız sorgu, ruh haline göre anlık öneri ("bu akşam hafif bir şey"), detaylı karne,
   arkadaş uyumu, reklamsız.
2. **Platform yönlendirme ortaklıkları** (ikincil): "Netflix'te izle" butonu üzerinden affiliate/ortaklık.
   Tarafsızlık algısını korumak için öneri sıralaması ortaklıktan asla etkilenmemeli — bu, pazarlamada
   açıkça söylenecek bir ilke olmalı.
3. **Reklam:** Önerilmez; "sana göre değil" diyen bir uygulamada sponsorlu içerik güveni bozar.
