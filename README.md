# Dans seçmelerinde prova kararları ve sıra belleği

**Araştırma sorusu** — Bir adayın 48 saat içinde prova, dinlenme ve uyku arasında nasıl karar verdiği, sahnede hareket sırasını doğru hatırlama oranını nasıl değiştirir?

Üç ajan aynı koreografileri öğrenir. **A1** sabit çalışma kurallarını izler. **A2** önceki seçimlerinin sonuçlarından öğrenir. **A3** kural önerisini deneyimden öğrendiği değerlerle birleştirir. Örneğin A1 yorgunluğu 80'e ulaşana kadar provayı sürdürebilir. Sahneye az kaldıysa toparlanmaya vakti yetmeyebilir. Kurallar doğru hareketi söylemez.

[**Ajanların özellikleri, karar tablosu ve örnekler**](agents/README.md) · [Deney protokolü](docs/PROTOKOL.md) · [Veri sözlüğü](docs/VERI_SOZLUGU.md) · [Kaynaklar](docs/KAYNAKLAR.md)

## Şu anda ne çalışıyor?

Veri üretimi, takvim, izinli eylemler, ortak yorgunluk ve uyku modeli, bellek izinin zamanla zayıflaması ve sıra doğruluğu hesabı hazır. Ajanların karar mekanizmaları ekip incelemesi için belgede tutuluyor. Hareketlerin belleğe nasıl kaydedileceği, geri çağırma, ajan politikaları ve deney yürütücüsü henüz kodlanmadı. `logs/` yalnızca boş kayıt şablonları içerir.

Proje kökünde Python 3.10 veya üzeriyle kontrolü çalıştırın. Ek paket, veritabanı veya ham AIST++ arşivi gerekmez.

```bash
python3 -B check.py
```

Windows'ta `py -3 -B check.py` kullanabilirsiniz. Kontrol, verilerin ve ortak ortamın tutarlılığını sınar. Deneyi başlatmaz.

## Bir turun akışı

Her turda aday ilk saat koreografiyi izler, ikinci saat kendisi dener ve iki saat eğitmenle çalışır. Kalan 44 saat, 88 yarım saatlik karara ayrılır. Aday 48. saatte sahneye çıkar. Performans süresi bittikten sonra sonraki turun saati başlar. Yorgunluk ve uyku baskısı turlar arasında taşınır.

| Tur | Zorluk | Süre | Sıradaki hareket sayısı | Farklı hareket sayısı |
|---|---|---:|---:|---:|
| 1 | Kolay | 90 sn | 30 | 6 |
| 2 | Orta | 120 sn | 40 | 12 |
| 3 | Orta-zor | 150 sn | 50 | 20 |
| 4 | Zor | 180 sn | 60 | 30 |

Ana deneyde ajanlar kendi programını seçer. Teknik kontrolde üçü aynı programı uygular. 30 ortak rastgelelik tohumu ile toplam **180 koşu, 720 performans ve performanslar dahil 4.320 ölçüm** planlandı. Tek ana ölçüt, doğru konumda hatırlanan hareketlerin oranıdır.

## Veriler nereden geliyor?

| Tür | Dosyalar ve kullanım |
|---|---|
| Dış kaynaktan alınan | `frames.csv` tek bir dansçının 10 [AIST++](https://google.github.io/aistplusplus_dataset/download.html) kaydından alınan 3B koordinatları içerir. Google LLC, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Koordinatlar kesildi ve altı ondalığa yuvarlandı. |
| Kaynaktan türetilen | `sources.csv` ve `motions.csv` kaynakları ve 40 parçayı tanımlar. `motion_qc.csv` kareler arasındaki değişimi özetler. |
| Proje için oluşturulan | Dört koreografinin sırası, geçişlerin seçimi, takvim, ajan tanımları, denenmek üzere önerilen parametreler ve koşu planı ekibin senaryosuna aittir. `transitions.csv` ve `preview_qc.csv` bu dizilerin koordinatlardan hesaplanan geçiş ölçülerini de içerir. |

Kaggle satırlarıyla bu diziler arasında doğrulanmış bir eşleşme bulunmadığı için Kaggle puanları kullanılmadı. AIST++ resmî dışlama listesiyle kontrol henüz yapılmadı. Bu senaryodan elde edilecek sonuçlar doğrudan gerçek dansçılara genellenemez.

## Hangi dosya ne işe yarıyor?

| Dosya | Görevi |
|---|---|
| [tables.py](tables.py) | Ortak parametreleri, eylemleri, öğretim planını ve deney koşullarını üretir. Eksik kayıt şablonlarını açar. |
| [motion.py](motion.py) | Parçaları dizilere yerleştirir, geçişleri hesaplar ve dört turun takvimini oluşturur. |
| [preview.py](preview.py) | Yapay kesitleri incelemek için `make()` ile normalize edilmiş kareler üretir. Geçişleri yalnızca önizlemede yumuşatır. |
| [manifest.py](manifest.py) | Her ajanı aynı tohumlarla iki koşula eşler. |
| [environment.py](environment.py) | Zamanı ve ortak durumu ilerletir, geçersiz eylemleri reddeder ve verilen cevapları puanlar. |
| [check.py](check.py) | Girdi, takvim, koşu planı ve puanlama hatalarını deneyden önce yakalar. |
| [provenance.py](provenance.py) | Ham dosyalar varsa koordinatları kaynak kayıtlarla karşılaştırır. |

## Tabloları yeniden üretmek

Yalnızca üretimi tekrarlamak gerektiğinde aşağıdaki komutları sırayla çalıştırın. Üretilen tabloların üzerine yazılır. `frames.csv`, `motions.csv` ve `sources.csv` repoda bulunmalıdır.

```bash
python3 -B tables.py
python3 -B motion.py
python3 -B preview.py
python3 -B manifest.py
python3 -B check.py
```

Orijinal dosyalar varsa `python3 -B provenance.py "/tam/yol/keypoints3d"` kaynak karşılaştırmasını tekrarlar ve `sources.csv` dosyasını yeniler.

Veri hazırlama kodlarının, kontrol betiklerinin ve belgelerin hazırlanmasında üretken yapay zekâ desteği kullanıldı.
