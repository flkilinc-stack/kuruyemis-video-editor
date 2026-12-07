# 03 · İlk Kayıt (Onboarding) Akışı

**Hedef:** 2 dakikanın altında, kullanıcı "test çözüyorum" değil "kendimi keşfediyorum" hissiyle
bitirsin. Sonunda ödül olarak **arketip ekranı** gelsin.

Soruların tamamı ve profile etkileri: `engine/data/onboarding.json`

## Akış

```
[Karşılama]  "Hayat, havasında olmadığın bir dizi için çok kısa."
     │
[8 senaryo sorusu]  tek ekranda tek soru, büyük kartlar, ilerleme çubuğu
     │
[Sevdiklerini seç]  popüler 24 yapımdan en az 3'ünü seç (afiş ızgarası)
     │                 + "Bunu sevmedim" için uzun basma (isteğe bağlı)
     │
[Hesaplanıyor…]     2 saniyelik animasyon: eksenler doluyor
     │
[Arketip ekranı]    "Sen bir Sessiz Şair'sin" + 3 belirleyici özellik + Paylaş
     │
[İlk 5 öneri]       gerekçeleriyle
     │
[Bildirim izni]     "Her hafta sana tek bir nokta atışı öneri gönderelim mi?"
```

Bildirim izni bilerek **en sonda** isteniyor: kullanıcı değeri gördükten sonra izin oranı
belirgin şekilde yüksek olur.

## Sorular

| # | Soru | Neyi ölçüyor |
|---|---|---|
| 1 | Cuma akşamı, yorgunsun. Hangisini açarsın? | Ana motivasyon (mizah / gerilim / düşünce / duygu) |
| 2 | Bir filmde seni en çok ne rahatsız eder? *(çoklu)* | Rahatsızlık hassasiyetleri |
| 3 | Bir hikâyenin sonu nasıl olmalı? | Final belirsizliği toleransı |
| 4 | Hangi karakter tipine kendini yakın buluyorsun? | Ahlaki gri alan, odak |
| 5 | Tempo konusunda hangisi sensin? | Tempo + önemi |
| 6 | Hangi atmosfer seni içine çeker? | Ton |
| 7 | Hikâye hangi dünyada geçsin? | Gerçeklik |
| 8 | Bir yapım bittiğinde içinde hangi his kalsın? | Duygusal hedef |

### Tasarım ilkeleri

- **Davranış sor, sıfat sorma.** "Yavaş filmleri sever misin?" yerine "Cuma akşamı ne açarsın?"
  İnsanlar kendilerini sıfatlarla yanlış tarif eder ama senaryolarda dürüst seçer.
- **Doğru cevap yok hissi.** Hiçbir seçenek diğerinden "daha entelektüel" görünmemeli.
- **Her seçenek en fazla 2-3 ekseni etkiler**, ağırlığı ile birlikte. Böylece tek bir yanlış
  tıklama profili bozmaz.
- **Önem sinyali ayrı:** "Her şey net çözülmeli" diyen kişi sadece tercih değil, *önem* de
  bildiriyor (`importance` alanı).
- **Atla butonu var.** Atlanan soru varsayılan (0.5, düşük güven) bırakılır.

## "Sevdiklerini seç" ekranı

Sorulardan daha güçlü sinyal buradan gelir; her seçilen yapım 10 eksenin hepsine kanıt ekler.
Izgara şu kurala göre seçilmeli: **her arketipten en az 3 yapım**, karışık sırayla, Türk ve yabancı
yapımlar birlikte. Böylece kullanıcının seçimi, ızgaranın kendisinin yanlılığını yansıtmaz.

## A/B testi için fikirler

- 8 soru vs. 5 soru + daha fazla yapım seçimi (hangisi daha isabetli profil üretiyor?)
- Arketip ekranı sorulardan sonra mı, ilk önerilerden sonra mı?
- Bildirim izni: onboarding sonunda vs. ilk "Tam benlikti" geri bildiriminden sonra.
