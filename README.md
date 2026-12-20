# Dans grubu seçmeleri

**Cognitive Architectures · CoALA ve CLARION ile motor dizi öğrenmesi**

Bir dansçı 48 saatlik hazırlık süresini prova, dinlenme ve uyku arasında nasıl paylaştırır? Çalışmamızda, açık kurallardan ve önceki denemelerden yararlanan ajanların hareket sırasını ne kadar doğru hatırladığını inceleyeceğiz.

Bu sürümde hareket verileri, deney planı, ortam kuralları ve doğrulama testleri hazır. Ajanların öğrenme algoritmaları, deneylerin tamamını çalıştıran uygulama ve jüri sonuçları henüz yok.

## İlk çalıştırma

Python 3.10 veya üzeri yeterli. Proje yalnızca Python standart kütüphanesini kullanır. İlk kontrol için AIST++ arşivini indirmenize gerek yok.

Depoyu ilk kez alıyorsanız aşağıdaki komutları çalıştırın.

```bash
git clone https://github.com/Gsll04/Cognitive-Architecture-Project.git
cd Cognitive-Architecture-Project
```

README.md ile aynı klasörde macOS veya Linux için `python3 -B check.py`, Windows için `py -3 -B check.py` çalıştırın. Kontroller başarılıysa iki satır da `OK` ile başlar. Testler `assert` kullandığı için Python'un `-O` seçeneğini kapalı tutun.

## Deney düzeni

| Grup | Ajanlar | Karşılaştırma |
|---|---|---|
| A | A1 açık kurallar, A2 örtük öğrenme, A3 CoALA + CLARION | Aynı başlangıç koşullarında mimarilerin etkisi |
| B | B1 hırslı, B2 dans deneyimi yüksek, B3 planlı | Aynı mimaride farklı özelliklerin prova kararlarına ve seçilme olasılığına etkisi |

Her turda ilk bir saat gözlem, ikinci saat bireysel deneme, sonraki iki saat eğitmenle çalışma için ayrılır. Serbest koşulda kalan 44 saatte ajan her yarım saatte bir karar verir. Sahneye 48. saatte çıkar. Bir sonraki turda bellek, fiziksel yorgunluk ve uyku ihtiyacı korunur.

| Tur | Zorluk | Sahne süresi | 3 saniyelik parça sayısı | Farklı parça | Farklı geçiş |
|---|---|---:|---:|---:|---:|
| 1 | Kolay | 90 sn | 30 | 6 | 6 |
| 2 | Orta | 120 sn | 40 | 12 | 20 |
| 3 | Orta-zor | 150 sn | 50 | 20 | 30 |
| 4 | Zor | 180 sn | 60 | 30 | 43 |

## Veriler nereden geliyor?

**AIST++ gerçek dans performanslarından hesaplanmış 3B eklem konumlarını sağlıyor.** Bu kayıtlardan hareket parçaları çıkardık. Dört koreografinin sırasını, altı ajanı ve seçme koşullarını proje için tasarladık. Kaynakta dansçıların bu hareketleri nasıl öğrendiğine dair deneme geçmişi bulunmuyor.

Aşağıdaki tablolar `data/` klasöründeki tüm dosyaları kapsar.

### 1. Dış kaynaktan aldığımız ve dönüştürdüğümüz veriler

| Dosya | Kaynak ve yaptığımız işlem |
|---|---|
| [frames.csv](data/frames.csv) | AIST++ içindeki D22 dansçısına ait 10 kaydın `keypoints3d_optim` alanını aldık. 60 FPS hızındaki 7.200 kareyi 40 parçaya böldük. Her karede 17 eklemin üç koordinatını altı ondalığa yuvarladık. |
| [motions.csv](data/motions.csv) | Orijinal dosya adları ile kare aralıklarını eşledik. M01–M40 kimliklerini, el ve ayak bileklerinin ortalama hızını ve hız gruplarını biz oluşturduk. |
| [sources.csv](data/sources.csv) | Kaynak dosyaların SHA-256 özetlerini ve koordinat karşılaştırma sonuçlarını kaydettik. Orijinal dosyaları depoya eklemedik. |

**Atıf ve lisans.** AIST++ Dance Motion Dataset anotasyonları Google LLC tarafından [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ile yayımlandı. [Veri tanımı](https://google.github.io/aistplusplus_dataset/factsfigures.html) · [Dosya biçimleri ve indirme](https://google.github.io/aistplusplus_dataset/download.html) · [Li ve ark., 2021, AI Choreographer](https://arxiv.org/abs/2101.08779). Özgün video kaynağı Tsuchida ve ark. (2019), *AIST Dance Video Database*. Bu atıf ve lisans bilgisi AIST++ anotasyonları içindir. Video ve müzik dosyaları bu depoda yer almıyor.

**Kaggle.** [Dance Motion Intelligence Dataset](https://www.kaggle.com/datasets/zara2099/dance-motion-intelligence-dataset) veri seçimi sırasında incelendi. CSV'deki her sekans kimliği tek satırda yer alıyordu. AIST++ kayıtlarıyla doğrulanmış bir eşleme de bulunmadığından Kaggle satırlarını, hareket etiketlerini ve puanlarını deney girdilerine katmadık.

### 2. Hareket kayıtlarından hesapladığımız tablolar

| Dosya | Hesaplanan bilgi |
|---|---|
| `motion_qc.csv` | Parça başına kare sayısı, gövde ölçeği ve ardışık kareler arasındaki konum değişimi |
| `movement_difficulty.csv` | Hız ve 250 ms içindeki yer değiştirmeden hesapladığımız göreli zorluk göstergesi. Uzman puanı içermez. |
| `movement_similarity.csv` | 40 × 40 yönlü parça çifti için poz benzerliği, uç pozların farkı ve geçiş maliyeti |

### 3. Gerçek hareketlerle oluşturduğumuz sentetik koreografiler

| Dosya | Bizim katkımız |
|---|---|
| `choreography.csv` | Kaynak parçaları yeni bir sıraya dizerek dört tur için 180 adım oluşturduk. |
| `rounds.csv` | Tur sürelerini ve düzeyleri belirledik. Her dizinin hızını ve geçiş sayılarını hesapladık. |
| `transitions.csv` | 176 geçişin 109'u kaynak kayıtta da ardışık. Geri kalan 67 bağlantıyı yeni diziler için biz kurduk. |
| `transfer_map.csv` | Bir önceki turla ortak olan geçişleri ve aynı başlangıçtan farklı bir harekete giden geçişleri işaretledik. |
| `preview_qc.csv` | Görselleştirme için yumuşatılan 67 geçişi ölçtük. Ara kareler yalnızca önizlemede kullanılır. Jüri özgün koordinatları esas alır. |

### 4. Proje için tasarladığımız sentetik girdiler ve kurallar

| Dosyalar | İşlev |
|---|---|
| `agents.csv`, `personality_profiles.csv`, `profile_variants.csv` | Ajan kimlikleri, tek özelliğin değiştiği kontrollü profiller ve çok özellikli seçme senaryosu |
| `cognitive_parameters.csv`, `physical_parameters.csv`, `sleep_parameters.csv`, `emotional_parameters.csv` | Bellek, motor beceri, yorgunluk, uyku, motivasyon, özgüven ve kaygı için başlangıç değerleri |
| `actions.csv`, `coaching.csv`, `error_types.csv`, `feedback_rules.csv` | Eylemlerin maliyeti, eğitmen programı, hata sınıfları ve düzeltme önerileri |
| `schedule.csv`, `fixed_plan.csv`, `blocked_plan.csv` | 48 saatlik takvim ve aynı etkinlikleri farklı sırayla uygulayan kontrol programları |
| `jury_criteria.csv`, `round_context.csv`, `config.json` | Puan ağırlıkları, tur baskısı, kontenjan ve diğer simülasyon ayarları |
| `experiment_conditions.csv`, `probes.csv`, `seeds.csv`, `run_plan.csv` | 16 deney için koşullar, ölçüm anları, 30 tohum ve planlanan 5.400 koşu ile 270 yeniden puanlama işlemi |

Kişilik ve fizyoloji katsayıları **pilot varsayımlarıdır**. Akademik çalışmalardan mekanizmaları seçerken yararlandık. Katsayıları gerçek katılımcılardan ölçmedik. [Kaynaklar ve varsayımlar](docs/KAYNAKLAR.md) her çalışmanın tasarımla ilişkisini açıklar.

### 5. Bizim oluşturduğumuz kayıt şablonları ve kod

[logs/](logs/) altındaki 13 CSV yalnızca sütun başlıklarını içerir. Gerçekleşen koşuların çıktılarını `results/<run_id>/` altında ayrı tutun. Bu klasör Git dışında kalır. Şablonların üzerine deney çıktısı yazmayın.

## Hangi dosyayı neden oluşturduk?

İlk kontrolde yalnızca `check.py` çalıştırmanız yeterli. Diğer betikleri, ilgili tabloyu değiştireceğiniz veya kaynak veriyi doğrulayacağınız zaman kullanın.

| Dosya | Neden ayrı tuttuk? | Ne zaman kullanılır? |
|---|---|---|
| [README.md](README.md) | Yeni katılan bir ekip üyesinin veri kaynaklarını, sınırları ve çalışma sırasını tek yerden görebilmesi için. | İlk kurulumda ve proje kapsamı değiştiğinde. |
| [check.py](check.py) | Bir tablodaki değişikliğin diğer tabloları, zaman çizelgesini veya jüri kurallarını bozup bozmadığını sınamak için. | İlk kurulumda ve her PR öncesinde çalıştırın. Veri dosyalarını değiştirmez. |
| [environment.py](environment.py) | Altı ajanın aynı yorgunluk, uyku, bellek ve puanlama kurallarına göre değerlendirilmesi için. | Ajan kodundan içe aktarın. Örneğin `advance` bir zaman adımını, `judge` bir performansı değerlendirir. |
| [tables.py](tables.py) | Profil, çalışma planı ve deney ayarlarını aynı tanımlardan tekrar üretebilmek için. | Başlangıç parametrelerini değiştirirken kullanın. Mevcut tasarım tablolarının üzerine yazar. |
| [motion.py](motion.py) | Kaynak hareketlerden zorluk ve benzerlik hesaplamak, parçaları dört koreografiye yerleştirmek için. | Hareket seçimi, geçişler veya koreografi düzeni değiştiğinde çalıştırın. |
| [preview.py](preview.py) | Farklı kayıtlardan gelen parçaları gösterirken ani sıçramaları azaltmak ve orijinal kareleri korumak için. | Görüntüleyicide `make()` kullanın. Betiği çalıştırmak `preview_qc.csv` raporunu yeniler. |
| [manifest.py](manifest.py) | Her deneyde hangi ajan, koşul ve rastgelelik tohumunun birlikte kullanılacağını kaydetmek için. | Deney koşulları veya tohumlar değiştiğinde `run_plan.csv` dosyasını yeniden üretin. Bu adım ajanları eğitmez. |
| [provenance.py](provenance.py) | Depodaki koordinatların AIST++ kaynaklarıyla eşleştiğini doğrulamak için. | Özgün kayıtlarla karşılaştırma gerektiğinde kullanın. `sources.csv` dosyasını günceller. |
| [.gitignore](.gitignore) | Ortak girdileri ve boş kayıt şablonlarını yerel dosyalardan ayırmak için. | Sanal ortamları, ham arşivleri ve `results/` altındaki çıktıları Git dışında tutar. |

Proje kodunun, sentetik tabloların, testlerin ve belgelerin hazırlanmasında OpenAI Codex desteği kullanıldı.

## Ekip için ilk adımlar

- **Ajan ve bellek** geliştirenler [ajan tablosu](data/agents.csv) ve [deney protokolü](docs/PROTOKOL.md) ile başlayabilir. Sahne sırasında ajanın doğru hareket sırasına ve jüri değerlendirmesine erişimini kapatın.
- **Görselleştirme** için `preview.make()` her turda pelvis merkezli kareler üretir. Ayak kayması, fiziksel denge ve müzik uyumu henüz görsel olarak doğrulanmadı.
- **Deney ve değerlendirme** için [veri sözlüğü](docs/VERI_SOZLUGU.md) ve [koşu planı](data/run_plan.csv) kullanılabilir. İlk karşılaştırma için `architecture` deneyinde 404 tohumunu seçin.

Aşağıdaki örnek ilk dört saatin takvimini ilerletir. Öğrenme veya jüri puanlaması yapmaz.

```python
from motion import read
from environment import resolve, initial, advance, EVENTS

row = read("run_plan")[0]
profile, config = resolve(row)
state = initial(profile)
for slot in range(8):
    action = EVENTS[1, slot]["action"]
    state = advance(profile, state, 1, slot, action, c=config)
print(state["clock_s"])  # 14400
```

## Tabloları yeniden üretme

Normal kullanımda bu adım isteğe bağlıdır. Üretim betikleri mevcut tabloları yeniden yazdığı için değişikliklerinizi koruyacak ayrı bir çalışma kopyası kullanın. `frames.csv`, `motions.csv`, `coaching.csv` ve `sources.csv` başlangıç dosyaları depoda bulunur.

```bash
python3 -B tables.py
python3 -B motion.py
python3 -B preview.py
python3 -B manifest.py
python3 -B check.py
```

Orijinal kayıtlar elinizdeyse `python3 -B provenance.py "/tam/yol/keypoints3d"` ile koordinatları tekrar karşılaştırabilirsiniz. Bu komut `sources.csv` dosyasını yeniler. AIST++ resmî dışlama listesi `ignore_list.txt` ile eşleştirme açık kaldı. Tek dansçının kayıtlarından üretilen bu senaryoda elde edilecek sonuçların insanlara genellenebilmesi için ayrıca doğrulama gerekir.
