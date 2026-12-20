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
| [Schmid ve ark., 2020](https://pubmed.ncbi.nlm.nih.gov/32730847/) | Meta-analizde uyku sonrası motor bellek kazanımı ortalamada küçük. Bu yüzden pekişme sınırlı ve sıfır etkili kontrol var. İnsanlardaki etki büyüklüğü simülasyon katsayısına çevrilmedi. |
| [Borbély, 2022](https://pubmed.ncbi.nlm.nih.gov/35502706/) | Uyanıklık ve uyku boyunca değişen uyku baskısı. İki süreçli modelin yalnız homeostatik fikrinden yararlanıldı. |
| [Wixted, 2004](https://doi.org/10.1146/annurev.psych.55.090902.141555) | Unutma ve girişim ayrı sınanır. Üstel biçim ve yarı ömürler pilot varsayımlarıdır. |
| [Branscheidt ve ark., 2019](https://pubmed.ncbi.nlm.nih.gov/30832766/) | Yorgunluğun beceri öğrenmesini etkileyebildiği deneyler. Biz doğrudan uygulamaya etki koyduk. Kalıcı etkiyi varsaymadık. |
| [Wulf ve Lewthwaite, 2016](https://pubmed.ncbi.nlm.nih.gov/26833314/) | Beklenti ve özerklik motivasyon değişkenlerini gerekçelendirir. Güncelleme hızları bize aittir. |
| [Nieuwenhuys ve Oudejans](https://pubmed.ncbi.nlm.nih.gov/22038472/) | Kaygı ve algısal motor performans ilişkisi. Burada tek yönlü maliyet bir hipotezdir. |
| [Nelson ve Narens, 1994](https://sites.socsci.uci.edu/~lnarens/1994/Nelson%26Narens_Book%20Chapter_1994.pdf) | İzleme ile kontrolü ayırdık. Güven hatası izleme, çalışma seçimi kontroldür. |
| [Human sensorimotor learning](https://pubmed.ncbi.nlm.nih.gov/21764294/) | Geri bildirimden yararlanma ve beceri edinimi için çerçeve. Yedi hata sınıfı projeye özgüdür. |
| [Transfer in Motor Sequence Learning](https://pmc.ncbi.nlm.nih.gov/articles/PMC4656827/) | Paylaşılan dizi yapısı ve öğrenme bağlamı aktarımı etkileyebilir. Aynı ve rakip geçişleri ayrı kaydediyoruz. |

## Hangi değerler değiştirilebilir?

Kişilik, bellek, duygu, zaman sabitleri, yük değişimleri ve ödül tercihleri pilot varsayımlarıdır. Varsayılanlar nötr adaylardan bir değişkeni ayırır. Maksimum etki sınırları tek bir unsurun sonuçları belirlemesini azaltmak için kullanılır. Hedefe göre sonuç üretmeyin. Önce sabit planı, ardından serbest koşulu deneyin. Sonuç yalnız dar bir ayar aralığında görülüyorsa bunu raporlayın. Başlama saati, iki kişilik kontenjan, jüri eşikleri ve ağırlıklar senaryo tercihleridir. 48 saat ve eğitim blokları ekip kararlarıdır.
