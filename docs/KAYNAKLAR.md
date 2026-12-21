# Kaynaklar ve varsayımlar

## Ölçülen veri

AIST++ Dance Motion Dataset, Google LLC, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Tanım](https://google.github.io/aistplusplus_dataset/factsfigures.html) · [Veri biçimi ve filtreleme](https://google.github.io/aistplusplus_dataset/download.html). Li, Yang, Ross ve Kanazawa (2021), AI Choreographer: Music Conditioned 3D Dance Generation with AIST++, ICCV. Özgün video kaynağı Tsuchida ve diğerleri (2019), AIST Dance Video Database, ISMIR.

D22, gMH, mMH0 ve ch01–ch10 için 10 kaydın keypoints3d_optim verisi alındı. Her dosya 720 kare, her parça 180 kare ve kare hızı 60 FPS. Paket koordinatları altı ondalığa yuvarlandı. sources.csv dosyasında her kaydın özeti var. Google'ın ignore_list.txt listesi yerel pakette yoktu. Resmî dışlama doğrulanmadı. Eksik veya dışlanmış kaydı kontrol etmeden verinin bütününe dair kalite iddiası kurmayın. Kaggle ile ortak kimlik doğrulanamadığından onun puanları buraya eklenmedi.

motions ve frames ölçümden türemiştir. Hareketlerin sıralaması, adaylar, performanslar ve deney koşulları tasarımdır. Kesimlerin müzik vuruşlarına denk geldiği doğrulanmadı. Tek dansçıdan türetilmiş veride ton, beden tipi ve dansçı çeşitliliği sınanamaz.

## Mekanizma seçimleri

| Dayanak | Bu projedeki karşılığı ve sınırı |
|---|---|
| [Sumers ve ark., Cognitive Architectures for Language Agents](https://arxiv.org/abs/2309.02427) | Çalışma ve uzun süreli bellek, iç eylem ve dış hareket ayrımı. Dil ajanından dans görevine uyarlama bize ait. |
| [Sun, Merrill ve Peterson, 2001](https://homepages.hass.rpi.edu/rsun/sun.cs01.pdf) | CLARION'da örtük öğrenme ve açık kuralların etkileşimi. Bu paket ilgili girişleri ve karar kayıtlarını tanımlar. |
| [Borbély, 2022](https://pubmed.ncbi.nlm.nih.gov/35502706/) | Uyanıklık ve uyku boyunca değişen uyku baskısı. İki süreçli modelin yalnız homeostatik fikrinden yararlanıldı. |
| [Wixted, 2004](https://doi.org/10.1146/annurev.psych.55.090902.141555) | Hareket izinin zamanla zayıflaması için kavramsal kaynak. Üstel biçim ve 48 saatlik yarı ömür proje varsayımlarıdır. |
| [Branscheidt ve ark., 2019](https://pubmed.ncbi.nlm.nih.gov/30832766/) | Yorgunluğun beceri öğrenmesini etkileyebildiği deneyler. Bu projede önerilen etki yalnızca o anki hatırlama olasılığına uygulanır. |

## Proje varsayımları

Dört turluk takvim ve ilk dört saatin dağılımı ekip kararıdır. Uyku zaman sabitleri, yorgunluk değişimleri, bellek kapasitesi, karar eşikleri, güven ve öğrenme katsayıları pilot önerileridir. Bu sayılar kaynaklardaki insan ölçümlerinden çıkarılmadı. [Ajan tasarımı](../agents/README.md) ve [deney protokolü](PROTOKOL.md) hangi değerlerin nasıl kullanılacağını açıklar.
