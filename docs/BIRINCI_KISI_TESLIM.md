# Birinci kişi — Koreografi, veri seti ve ortak simülasyon ortamı

**Durum: 26 Aralık 2026** · [Proje özeti](../README.md) · [Protokol](PROTOKOL.md)

Bu belge birinci kişinin görev teslim durumunu gösterir. Ana deney sonuçlarını veya diğer ekip üyelerinin tamamlamadığı ajan uygulamalarını içermez.

## 3.1. Koreografi algoritmasının değerlendirilmesi

| Görev | Durum | Kanıt |
|---|---|---|
| Dört koreografinin süre, hareket sayısı ve çeşitliliği | Tamamlandı | `data/rounds.csv`: 90/120/150/180 sn; 30/40/50/60 hareket; 6/12/20/30 farklı hareket. |
| Konum ve hız farklarına dayalı geçiş ölçümü | Tamamlandı | `motion.py`, `data/transitions.csv`, [koreografi açıklaması](KOREOGRAFI.md). |
| Altı saniyelik grup bütünlüğü | Tamamlandı | 40 üç saniyelik parçadan 20 kesintisiz grup; ham kare ve grup içi sıra korunur. |
| Referans ve rastgele karşılaştırma | Tamamlandı | `data/composition_comparison.csv`, `data/composition_random_trials.csv`: tur başına 30 rastgele kontrol; toplam 120 kontrol dizilimi. Bütün yöntemlerde grup tekrar sayıları aynı. |
| Görsel önizleme | Hazır | `viewer.py`: tur, yöntem ve kamera seçimi ile ham/yumuşatılmış hareketler. Final rapor için temsilî görseller ve dört turun son görsel incelemesi ayrıca seçilmeli. |
| Problemli kesitlerin görsel düzeltilmesi | Tamamlandı (önizleme) | `preview.py`: 74 kaynak dışı geçiş için hareketli geçiş üretildi. Ham veriler ve cevap anahtarı değişmedi. |

İlk iki tur için giriş–gelişme–zirve–kapanış, son iki tur için iki aynı nakarat, tempo düşüşü ve dance break yapısı oluşturuldu. Hedef hareket yoğunluğuna sapma dört turda da azaldı. Rastgele kontrol ortalamasına göre ortalama ve maksimum geçiş maliyeti tur 2–4’te düştü, tur 1’de arttı. Eski referansa göre dört turda da ortalama geçiş maliyeti daha yüksek. Dolayısıyla kompozisyon kurallarının getirisi ve geçiş maliyeti arasındaki ödünleşim raporlanmalı. Sanatsal kalite, müzik uyumu ve fiziksel güvenlik ölçülmedi.

## 3.2. Ortak simülasyon ortamı

**Uygulandı.** `environment.py` üç ajanın ortak kurallarını ve [gözlem/eylem arayüzünü](ENVIRONMENT_API.md) içerir.

- Her turda 48 saat hazırlık: ilk dört saat zorunlu, kalan 44 saat 88 yarım saatlik karar. Performans 48. saatte, sonrasında yeni tur.
- Altı serbest eylem: gözlem, tam prova, hedefli prova, zihinsel tekrar, dinlenme ve uyku.
- Konuma bağlı ortak hareket belleği, doygunlaşan öğrenme, aralıklı başarılı geri çağırma ile kararlılık ve 48–120 saatlik adaptif unutma yarı ömrü.
- Fiziksel/bilişsel yorgunluk, uyku baskısı ve yüksek uyku baskısının öğrenme üzerindeki logaritmik etkisi.
- Her turun başında F=10, C=10, S=20 ve boş hareket belleği. Ajanın strateji deneyimi ortam dışında korunabilir.
- Gizli cevap anahtarı, ipucusuz sahne performansı, konum bazlı sıra doğruluğu, T0–T5 ölçümleri ve eylem geri bildirimi.

Ajanın kural seçimi, Q değerleri ve güven güncellemesi ortamda değildir. A1, A2, A3 kodları ve deney yürütücüsü henüz mevcut değildir. Bu nedenle ortak ortamın hazır olması ana deneyin tamamlandığı anlamına gelmez.

## 3.3. Veri ve kapsam temizliği

- **Tamamlandı:** A1/A2/A3 dışında grup B için etkin ajan veya deney koşulu bulunmadı. Serbest ve sabit koşullar korunur; sabit koşul teknik kontroldür.
- **Tamamlandı:** `config.json`, `cognitive_parameters.csv`, `physical_parameters.csv` ve `sleep_parameters.csv` içindeki toplam 30 ortak parametre alanı ortamın kaynak kodunda kullanılır. Tasarımda kullanılan bir parametre sırf ana araştırma ölçütü olmadığı için kaldırılmadı.
- **Tamamlandı:** Harici AIST++ anotasyonları, türetilmiş koordinatlar, proje tarafından üretilen deney girdileri ve sonuçlar [veri sözlüğünde](VERI_SOZLUGU.md) ayrıldı. Kaggle puanları eşleşme doğrulanmadığı için kullanılmaz; ham arşivler ve `results/` Git dışındadır.
- **Tamamlandı:** Kaynaklar ve CC BY 4.0 anotasyon lisansı [kaynaklar belgesinde](KAYNAKLAR.md). On kaynak kaydı için koordinat doğrulaması `matched_6dp`.
- **Tamamlandı:** AIST++ v1.0 dışlama listesinde 45 benzersiz kayıt vardır; kullandığımız 10 kaynak kimliğinden hiçbiri listede yoktur. `official_exclusion_check=not_excluded`. Yerel 10 orijinal kaydın SHA-256 değerleri de kaynak tablosuyla yeniden eşleşti. Liste `data/aist_ignore_list.txt` içinde saklanır ve `check.py` ile kontrol edilir.

## 3.4. Testler ve pilot

26 Aralık 2026'da `check.py` ve `python3.12 -B -m unittest -v test_composition test_environment` başarılı: **34 test (9 koreografi + 25 ortam)**.

| Kontrol | Sonuç |
|---|---|
| Prova ve gözlem/hatırlama ile öğrenme; hedefli çalışma | Geçti |
| Dinlenme, uyku ve ortak unutma; kararlılığın sınırları | Geçti |
| Takvim, zorunlu bloklar, geçersiz eylem ve tur sıfırlama | Geçti |
| Aynı tohum ve sabit programdaki üç bağımsız ortam koşusu | Geçti |
| Gizli cevap anahtarı, ipucusuz performans, ara ölçümün durum değiştirmemesi | Geçti |
| Koreografi grup bütünlüğü, tekrarlar ve önizleme/ham veri ayrımı | Geçti |

Son pilot: 11 tanısal program, 12 pilot tohumu, 132 koşu, 528 performans. Duyarlılıkta 20 alternatif parametre-program birleşimiyle 240 ek koşu ve 960 performans. Örnek ortalama sıra doğruluğu: yalnız tam prova %41,3; yalnız dinlenme %26,1; dengeli %71,8; uyku yerine dinlenmeli dengeli program %58,3. Bunlar sabit tanısal programların simülasyon çıktılarıdır, ajan başarı oranları değildir. Son koreografi pilot CSV'leri önceki bellek-v2 çıktılarıyla birebir aynıdır. [Tam pilot değerlendirmesi](PILOT_DEGERLENDIRME.md).

## 3.5. Rapor sorumlulukları

| Rapor bölümü | Yazılacak içerik | Kaynak/kanıt |
|---|---|---|
| Description of the Project — Scope, Task and Materials | 48 saatlik dört görev, AIST++ verisi, koreografi süre/çeşitliliği, kapsam ve kapsam dışı ölçütler | README, veri sözlüğü, `data/rounds.csv`, KAYNAKLAR |
| Theoretical Framework — Cognitive-Science Background | Konuma bağlı bellek, öğrenme/unutma, aralıklı hatırlama, fiziksel/bilişsel yorgunluk ve uyku baskısı; dayanak ile projeye ait sayısal varsayımları ayırma | KAYNAKLAR, ENVIRONMENT_API |
| Demonstration Procedure | Altı saniyelik gruplar, eşlenmiş grup çoklu kümeleri, geçiş maliyeti, kompozisyon kuralları; ortam ve pilot işlemleri | KOREOGRAFI, ENVIRONMENT_API, PILOT_DEGERLENDIRME |
| Discussion and Conclusion | Geçiş/kompozisyon ödünleşimi, veri kapsamı, insanlardan kalibre edilmemiş katsayılar, dışlama kontrolü durumu, sabit tanısal programların sınırları | KOREOGRAFI, KAYNAKLAR, PILOT_DEGERLENDIRME |

Bu bölümlerin teknik dayanakları hazırdır; rapor şablonuna aktarım ve kaynakların nihai kaynakça biçimine dönüştürülmesi henüz ayrı teslim işidir. Ana hipotez için sonuç yalnız ajan deneyleri tamamlandığında eklenmelidir.

## 3.6. Görev bağımlılıkları ve kalan işler

1. Dışlama listesi kontrolü tamamlandı; veri değişirse yeniden çalıştırmak.
2. Dört final koreografiyi oynatıcıda son kez incelemek; rapor için bir geçiş, bir bölüm profili ve koreografi karşılaştırma tablosunu seçmek. Sanatsal kalite iddiası eklememek.
3. Ekipçe veri sürümü, ortak katsayılar ve eylem arayüzünü onaylayıp sabitlemek. Veri değiştirilirse kontrol/test/pilot tekrar edilmeli.
4. Ajan geliştiricilerine `environment.py`, ENVIRONMENT_API ve örnek test komutlarını teslim etmek. Karar ve Q güncellemesi onların sorumluluğundadır. Entegrasyon sonrası gerçek üç ajan için sabit koşul eşitliği ve politika veri erişimi kontrol edilmelidir.
5. Raporun birinci kişiye ait bölümlerini yazmak; deney yürütücüsünün ana sonuçlarına bağlı karşılaştırmaları sonuçlar oluşana kadar açık bırakmak.
6. Teslimden önce yalnız gerekli kod, hafif türetilmiş veriler ve belgeleri commit için gözden geçirmek; ham arşivleri ve Git dışındaki sonuç klasörlerini dahil etmemek.

**Teknik teslim:** Dört koreografi, üretim/karşılaştırma betikleri, ortak ortam ve testleri hazır; kaynak dışlama kontrolü tamamlandı; final görsel/rapor teslimi ve ekip entegrasyon onayı açık.
