# Dans seçmelerinde prova kararları ve sıra belleği

**Araştırma sorusu** — Bir adayın 48 saat içinde prova, dinlenme ve uyku arasında nasıl karar verdiği, sahnede hareket sırasını doğru hatırlama oranını nasıl değiştirir?

Üç ajan aynı koreografileri öğrenir. **A1** sabit çalışma kurallarını izler. **A2** önceki seçimlerinin sonuçlarından öğrenir. **A3** kural önerisini deneyimden öğrendiği değerlerle birleştirir. Örneğin A1 yorgunluğu 80'e ulaşana kadar provayı sürdürebilir. Sahneye az kaldıysa toparlanmaya vakti yetmeyebilir. Kurallar doğru hareketi söylemez.

[**Ajanların özellikleri, karar tablosu ve örnekler**](agents/README.md) · [Deney protokolü](docs/PROTOCOL.md) · [Veri sözlüğü](docs/DATA_DICTIONARY.md) · [Kaynaklar](docs/SOURCES.md) · [Birinci kişi teslim durumu](docs/PERSON1_DELIVERABLES.md)

## Şu anda ne çalışıyor?

Veri üretimi, fiziksel geçiş ve kompozisyon kuralları ile dört koreografinin oluşturulması, takvim, ortak ortam, fiziksel ve bilişsel yorgunluk, uyku baskısı, hareket belleği, uyku baskısına bağlı öğrenme, aralıklı geri çağırmayla bellek kararlılığı, adaptif unutma, geri çağırma ve sıra doğruluğu hesabı hazır. [Ortam arayüzü](docs/ENVIRONMENT_API.md) ajanların ve deney yürütücüsünün kullanacağı sözleşmeyi tanımlar. Ajan politikaları ve deney yürütücüsü henüz kodlanmadı. `logs/` yalnızca boş kayıt şablonları içerir. Katsayılar pilot varsayımlarıdır; ana deney yapılmadı. [Pilot değerlendirmesinde](docs/PILOT_EVALUATION.md) tanısal programlar ve parametre duyarlılığı ayrı tohumlarla incelendi.

Proje kökünde Python 3.10 veya üzeriyle kontrolü çalıştırın. Ek paket, veritabanı veya ham AIST++ arşivi gerekmez.

```bash
python3 -B check.py
python3 -B -m unittest -v test_composition test_environment
```

Windows'ta `python3` yerine `py -3` kullanabilirsiniz. 26 Aralık 2026 kontrolünde veri doğrulaması ve 34 birim testi (9 koreografi, 25 ortam) geçti. Son koreografiyle 11 tanısal program × 12 pilot tohumu × 4 tur = 528 performans üretildi; pilot çıktı dosyaları önceki bellek-v2 pilotuyla bayt düzeyinde aynıdır. Kontroller gerçek ajan politikalarını çalıştırmaz. On kaynak kaydı AIST++ v1.0 dışlama listesine göre ayrıca doğrulandı; 45 dışlanan kimlikle kesişim yok. Ana deneyden önce ekipçe yapılandırma onayı ve ajan entegrasyon kontrolü tamamlanmalıdır.

## Bir turun akışı

Her turda üç aday da ilk iki saat kendi koreografisini inceler: ilk saat iki gözlem bloğu, ikinci saat iki bağımsız deneme ve kendi kendine referansla kontrol bloğu. Ardından iki saat aynı dört eğitmenli çalışma bloğuna katılır. Bu dört saat zorunludur; ajan politikaları seçim yapmaz. Kalan 44 saat, 88 yarım saatlik karara ayrılır. Aday 48. saatte sahneye çıkar. Performans süresi bittikten sonra sonraki turun saati başlar. Her tur ayrı bir 48 saatlik hazırlık görevini temsil eder. Performans yükü kaydedilir; sonraki tur F = 10, C = 10 ve S = 20 ile başlar. Konuma bağlı bellek izleri, kararlılık ve hata geçmişi sıfırlanır. A2 ve A3'ün strateji deneyimi aynı koşu içinde korunur.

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
| Dış kaynaktan alınan | `frames.csv` tek bir dansçının 10 [AIST++](https://google.github.io/aistplusplus_dataset/download.html) kaydından alınan 3B koordinatları içerir. Google LLC tarafından [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ile lisanslanan AIST++ anotasyonlarından türetilmiştir. Koordinatlar kesildi ve altı ondalığa yuvarlandı. Orijinal video ve müzik bu pakete dahil değildir. |
| Kaynaktan türetilen | `sources.csv` ve `motions.csv` kaynakları ve 40 parçayı tanımlar. `motion_qc.csv` kareler arasındaki değişimi özetler. |
| Proje için oluşturulan | Dört koreografinin sırası, kompozisyon hedefleri ve geçişlerin seçimi, takvim, ajan tanımları, denenmek üzere önerilen parametreler ve koşu planı ekibin senaryosuna aittir. `transitions.csv` ve `preview_qc.csv` bu dizilerin koordinatlardan hesaplanan geçiş ölçülerini de içerir. |

Kaggle satırlarıyla bu diziler arasında doğrulanmış bir eşleşme bulunmadığı için Kaggle puanları kullanılmadı. AIST++ v1.0 resmî dışlama listesinde kullandığımız 10 kayıttan hiçbiri yer almıyor. Bu kontrol kayıtların dışlanmadığını gösterir; hareketlerin bütün kalite özelliklerini doğrulamaz. Bu senaryodan elde edilecek sonuçlar doğrudan gerçek dansçılara genellenemez.

## Koreografi oluşturma

AIST++ kaynaklarından gelen ikişer kesintisiz üç saniyelik hareket, altı saniyelik bir grup olarak korunur. Eski geçiş optimizasyonu çıktısı `data/choreography_reference.csv` dosyasındadır. Geliştirilmiş yöntem bu dizinin grup tekrar sayılarını değiştirmeden ilk iki turda giriş, gelişme, zirve ve kapanış; üçüncü ve dördüncü turda iki aynı nakarat, tempo düşüşü, dance break ve kapanış oluşturur. Rastgele dizilim de aynı grup çoklu kümesini kullanır. Ana deneyin cevap anahtarı sadece geliştirilmiş `data/choreography.csv` dosyasıdır.

[Algoritma, karşılaştırma ve sınırlamalar](docs/CHOREOGRAPHY.md). Önizlemeyi çevrimdışı tarayıcıda açmak için:

```bash
python3 -B viewer.py
```

`choreography_viewer_final_en.html` dosyasını proje kökünde açın. Oynatıcı İngilizce arayüze sahiptir. Tur, yöntem, ham, 0,5/0,7 saniyelik yumuşatılmış veya 0,6 saniyelik hareketli geçiş görünümü ve kamera yönü seçilebilir.

## Hangi dosya ne işe yarıyor?

| Dosya | Görevi |
|---|---|
| [tables.py](tables.py) | Ortak parametreleri, eylemleri, öğretim planını ve deney koşullarını üretir. Eksik kayıt şablonlarını açar. |
| [motion.py](motion.py) | Referansı doğrular, kompozisyon dizilerini ve geçiş karşılaştırmalarını üretir, dört turun takvimini oluşturur. |
| [composition.py](composition.py) | Bölüm hedeflerini, motif ve tekrar kurallarını, eski algoritmayı ve çoklu küme üzerinde kompozisyon aramasını tanımlar. |
| [viewer.py](viewer.py) | Üç yöntemin 3B iskelet karelerini çevrimdışı HTML oynatıcıya aktarır. |
| [test_composition.py](test_composition.py) | Kompozisyon kurallarını, veri eşitliğini ve önizleme ayrımını test eder. |
| [preview.py](preview.py) | Yapay kesitleri incelemek için `make()` ile normalize edilmiş kareler üretir. Geçişleri yalnızca önizlemede yumuşatır. |
| [manifest.py](manifest.py) | Her ajanı aynı tohumlarla iki koşula eşler. |
| [environment.py](environment.py) | Ortak durumu ilerletir, hareket izlerini öğrenir ve unutur, geri çağırma üretir ve performansı puanlar. |
| [check.py](check.py) | Girdi, takvim, koşu planı ve puanlama hatalarını deneyden önce yakalar. |
| [test_environment.py](test_environment.py) | Öğrenme, unutma, eylemler, gizli değerlendirme ve sabit program eşitliğini test eder. |
| [pilot_environment.py](pilot_environment.py) | Ana deneyden ayrı 12 pilot tohumuyla tanısal programları ve parametre duyarlılığını çalıştırır. |
| [provenance.py](provenance.py) | Kaynak kimliklerini sabit dışlama listesine, ham dosyalar varsa koordinatları kaynak kayıtlara göre doğrular. |

## Tabloları yeniden üretmek

Yalnızca üretimi tekrarlamak gerektiğinde aşağıdaki komutları sırayla çalıştırın. Üretilen tabloların üzerine yazılır. `frames.csv`, `motions.csv` ve `sources.csv` repoda bulunmalıdır.

```bash
python3 -B tables.py
python3 -B motion.py
python3 -B preview.py
python3 -B manifest.py
python3 -B check.py
python3 -B -m unittest -v test_composition test_environment
```

Arşivlenmiş referans dizilimi üretim sırasında değiştirilmez.

Orijinal dosyalar varsa `python3 -B provenance.py "/tam/yol/keypoints3d"` kaynak karşılaştırmasını tekrarlar ve `sources.csv` dosyasını yeniler.

Veri hazırlama kodlarının, kontrol betiklerinin ve belgelerin hazırlanmasında üretken yapay zekâ desteği kullanıldı.
