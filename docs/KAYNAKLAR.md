# Kaynaklar ve varsayımlar

## Ölçülen veri

AIST++ Dance Motion Dataset, Google LLC, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Tanım](https://google.github.io/aistplusplus_dataset/factsfigures.html) · [Veri biçimi ve filtreleme](https://google.github.io/aistplusplus_dataset/download.html). Li, Yang, Ross ve Kanazawa (2021), AI Choreographer: Music Conditioned 3D Dance Generation with AIST++, ICCV. Özgün video kaynağı Tsuchida ve diğerleri (2019), AIST Dance Video Database, ISMIR.

D22, gMH, mMH0 ve ch01–ch10 için 10 kaydın keypoints3d_optim verisi alındı. Her dosya 720 kare, her parça 180 kare ve kare hızı 60 FPS. Paket koordinatları altı ondalığa yuvarlandı. sources.csv dosyasında her kaydın özeti var. [AIST++ resmî indirme sayfası](https://google.github.io/aistplusplus_dataset/download.html#data-formats), kötü yeniden yapılandırılmış anotasyonların dışlanmasını önerir. 26 Aralık 2026'da ekip tarafından [AIST++ v1.0 sürümünden](https://github.com/google/aistplusplus_dataset/releases/tag/v1.0) edinilen `ignore_list.txt` içindeki 45 benzersiz kayıt kimliği, kullanılan on kaynak dosyasının uzantısız kimlikleriyle karşılaştırıldı. Kesişim boştur (0/10). `sources.csv` içindeki `official_exclusion_check` değeri bu nedenle `not_excluded` olarak güncellendi. İndirilen 1217 baytlık dosyanın SHA-256 özeti `be44c54baa91a1aff18306da2f3fc44abd1adfbb32317ac9f9b1362685415339`. Boş satırlar ve satır başı/sonu boşlukları temizlenmiş, kayıt kimlikleri aynı sırada korunmuş sürüm `data/aist_ignore_list.txt` dosyasına kaydedilmiştir (SHA-256: `3b12cc6245d7e23c852220e23d5c3fa941baf17824624afaf31f079b326eeb80`). `check.py` liste bütünlüğünü, kaynak kimliklerini ve CSV durumunu doğrular; `provenance.py` yeniden kaynak doğrulaması yapıldığında aynı listeyi kullanır. On orijinal kaydın SHA-256 özetleri de yerel dosyalarla yeniden eşleştirildi. Liste kontrolü kayıtların dışlanmadığını gösterir; tüm karelerin hatasız, hareketlerin sanatsal veya fiziksel olarak uygun olduğunu göstermez. Kaggle ile ortak kimlik doğrulanamadığından onun puanları buraya eklenmedi.

AIST++ lisansı anotasyonlar içindir; orijinal video ve müzik kullanılmadı. Kaynak koordinatları işlenmiş ve kırpılmıştır. `motions.csv` ve `frames.csv` ölçümden türemiştir. Hareketlerin sıralaması, adaylar, performanslar ve deney koşulları tasarımdır. Kesimlerin müzik vuruşlarına denk geldiği doğrulanmadı. Tek dansçıdan türetilmiş veride ton, beden tipi ve dansçı çeşitliliği sınanamaz.

## Mekanizma seçimleri

| Dayanak | Bu projedeki karşılığı ve sınırı |
|---|---|
| [Sumers ve ark., Cognitive Architectures for Language Agents](https://arxiv.org/abs/2309.02427) | Çalışma ve uzun süreli bellek, iç eylem ve dış hareket ayrımı. Dil ajanından dans görevine uyarlama bize ait. |
| [Sun, Merrill ve Peterson, 2001](https://homepages.hass.rpi.edu/rsun/sun.cs01.pdf) | CLARION'da örtük öğrenme ve açık kuralların etkileşimi. Bu paket ilgili girişleri ve karar kayıtlarını tanımlar. |
| [Borbély, 2022](https://pubmed.ncbi.nlm.nih.gov/35502706/) | Uyanıklık ve uyku boyunca değişen uyku baskısı. İki süreçli modelin yalnız homeostatik fikrinden yararlanıldı. |
| [Wixted, 2004](https://doi.org/10.1146/annurev.psych.55.090902.141555) | Hareket izinin zamanla zayıflaması için kavramsal kaynak. Üstel biçim, 48 saatlik temel ve 120 saatlik maksimum yarı ömür proje varsayımlarıdır. |
| [Branscheidt ve ark., 2019](https://pubmed.ncbi.nlm.nih.gov/30832766/) | Yorgunluğun beceri öğrenmesini etkileyebildiği deneyler. Bu projede fiziksel ve bilişsel yorgunluk cezaları o anki geri çağırma olasılığına uygulanır; uyku baskısı için ayrıca ayrı bir öğrenme etkisi vardır. |
| [Newbury, Crowley, Rastle ve Tamminen, 2021](https://doi.org/10.1037/bul0000348) | Öğrenme öncesi ve sonrası akut uyku yoksunluğu ile bellek performansı arasındaki ilişkiyi meta-analiz eder. Öğrenme katsayısına eklenen logaritmik uyku cezası çalışmadan kalibre edilmemiş proje modelidir. |
| [Lee ve Genovese, 1988](https://eric.ed.gov/?id=EJ395930) | Motor beceri ediniminde aralıklı ve yoğun uygulamaların tutma performansıyla ilişkisini inceler. Kararlılık için aralıklı başarılı geri çağırma fikrine kavramsal dayanak; iki saat ve altı başarı eşikleri deneysel olarak alınmamıştır. |
| [Donovan ve Radosevich, 1999](https://doi.org/10.1037/0021-9010.84.5.795) | Aralıklı uygulamaya ilişkin meta-analiz, görev türü ve denemeler arası sürenin etkiyi değiştirdiğini belirtir. Önerilen kararlılık artışının dansa özgü nicel kalibrasyonu değildir. |

## Proje varsayımları

Dört turluk takvim ve ilk dört saatin dağılımı ekip kararıdır. Uyku zaman sabitleri, fiziksel ve bilişsel yorgunluk değişimleri, öğrenme katsayıları, karar eşikleri, güven ve öğrenme katsayıları pilot önerileridir. Bu sayılar kaynaklardaki insan ölçümlerinden çıkarılmadı. [Ajan tasarımı](../agents/README.md) ve [deney protokolü](PROTOKOL.md) hangi değerlerin nasıl kullanılacağını açıklar.

Bilişsel yorgunluk, fiziksel yorgunluktan ayrı tutulan 0–100 aralığında bir simülasyon değişkenidir. Eylem başına değişim değerleri ve geri çağırmadaki ceza dağılımı insan verilerinden kalibre edilmemiştir. Uyku, uyku baskısını azaltır ve toparlanma sağlar; modele ayrı bir bellek konsolidasyonu etkisi eklenmemiştir.

Tur başında fiziksel ve bilişsel yorgunluk ile uyku baskısının sıfırlanması, her 48 saatlik görevin aynı bedensel başlangıç durumuyla karşılaştırılması için seçilmiş deney tasarımıdır; gerçek bir toparlanma süresini modellemez.
