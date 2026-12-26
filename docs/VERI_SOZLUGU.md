# Veri sözlüğü

[Genel bakış](../README.md) · [Protokol](PROTOKOL.md)

`frames.csv`, `motions.csv` ve `sources.csv` AIST++ anotasyonlarının kesilmiş/türetilmiş kayıtlarıdır. Diğer deney girdileri ve kompozisyon dizileri proje tarafından oluşturulur. `logs/` boş şablonları, Git dışındaki `results/` üretilmiş pilot/deney kayıtlarını tutar. `sources.csv` içinde `matched_6dp` koordinatların altı ondalıkta kaynakla eşleştiğini, `not_excluded` ise kaynak kimliğinin sabit AIST++ v1.0 dışlama listesinde bulunmadığını belirtir. Kaynak ve deney sonuçları birbirinin yerine kullanılmaz.

CSV dosyaları UTF-8 ve virgül ayrımlıdır. Süreler `_s` ile saniye, `_h` ile saat cinsinden verilir. Tur ve hareket sırası 1'den, kare ve yarım saatlik blok (`slot`) 0'dan başlar. `end_exclusive` aralığa dahil edilmez.

## data/ altındaki girdiler ve üretilen tablolar

| Dosya | İçerik |
|---|---|
| sources.csv | Kaynak dosya adı, SHA-256 özeti, kare sayısı, kullanılan alan ve doğrulama durumu |
| aist_ignore_list.txt | AIST++ v1.0 dışlama listesi; 45 benzersiz kimlik, satır boşlukları temizlenmiş; kaynak doğrulamasında kullanılır |
| motions.csv | Parça kimliği, kaynak kare aralığı, saniyedeki kare sayısı, uzuv hızı ve hız çeyreği |
| frames.csv | Her parça için 180 kare, her kare için 17 eklemin x, y, z koordinatları |
| motion_qc.csv | Parça başına kare değişimleri ve gövde ölçeği |
| choreography.csv | Tur, konum, saniye aralığı, hareket kimliği ve altı saniyelik grup konumu (phrase). Geliştirilmiş dizilim, değerlendiricinin cevap anahtarı |
| transitions.csv | Ardışık konumlar, hareketler, konum ve hız farkları. `native=1` kaynakta kesintisiz devam eden geçişi belirtir. |
| choreography_reference.csv, transitions_reference.csv | Eski geçiş algoritmasının dondurulmuş dizilimi ve aynı ham koordinatlardan hesaplanan geçişleri |
| choreography_random.csv, transitions_random.csv | İlk sabit rastgele örneğin aynı grup tekrarlarıyla oluşturulan dizilimi ve geçişleri |
| composition_groups.csv | 20 kesintisiz altı saniyelik grup, iki hareket kimliği, ortalama uzuv hızı |
| composition_plan.csv | Tur, yöntem, grup konumu, kompozisyon bölümü, grup kimliği, hedef ve normalize edilmiş hareket yoğunluğu |
| composition_comparison.csv | Üç yöntemin tur bazında ortalama/maksimum tüm geçiş ve grup sınırı maliyetleri, enerji MAE, motif sayıları, nakarat eşitliği, dance break, giriş vurgusu ve hazırlık kontrolleri, aynı kaynak sınırı ve en uzun kaynak zinciri, kural kontrolleri |
| composition_random_trials.csv | Her tur için 30 sabit tohumlu rastgele dizilimin aynı karşılaştırma ölçütleri |
| preview_qc.csv | Geliştirilmiş dizilimin yapay geçişlerinin önizleme aralığı ve yumuşatma sonrası en büyük kare farkı |
| rounds.csv | Turun başlangıç ve sahne zamanı, süre, adım, farklı hareket ve geliştirilmiş dizilimdeki farklı geçiş sayısı |
| schedule.csv | Her turda 96 hazırlık bloğu ve bir performans. `global_start_s` koşu başlangıcına göredir. |
| agents.csv | A1, A2, A3 kimlikleri ve strateji adları. Kural önerileri [ayrı belgede](../agents/README.md) tutulur. |
| actions.csv | Yarım saatlik eylem başına fiziksel ve bilişsel yorgunluk değişimleri. Sahne yükü süreyle hesaplanır. |
| config.json | Serbest eylemler, üç ortak uyarı eşiği, en yüksek geri çağırma kayıpları ve fiziksel/bilişsel sahne yükü |
| physical_parameters.csv | Başlangıç yorgunluğu, 0–100 |
| sleep_parameters.csv | Başlangıç uyku baskısı, 0–100 ve uyku ile uyanıklığın zaman sabitleri |
| cognitive_parameters.csv | Başlangıç bilişsel yorgunluğu, temel ve maksimum iz yarı ömrü, öğrenme katsayıları, referans hareket sayısı, logaritmik uyku cezasının eşiği/şekli/üst sınırı, kararlılık için minimum kuvvet/aralık/başarı sayısı ve başarısız hatırlamada atlama olasılığı. |
| coaching.csv | Eğitmenli dört bloğun odağı ve ipucu |
| error_types.csv ve feedback_rules.csv | Atlanan, gereksiz tekrarlanan veya yanlış sıradaki hareket ve ilgili ipucu. Hedefteki doğru tekrar hata sayılmaz. |
| experiment_conditions.csv | `architecture/free` ve `control/fixed` koşulları, ortak sıra ölçütü |
| fixed_plan.csv | Kontrolde her turda aynı 88 eylem. 32 blok uykuya ayrılır. |
| seeds.csv | Tekrar numarası ve ajanlar arasında eşlenen tohum |
| run_plan.csv | Her `run_id` için deney, ajan, tohum ve program |
| probes.csv | Tur içindeki altı ölçümün kimliği ve zamanı |

## logs/ altındaki şablonlar

`run_id`, `round` ve `slot` ortak alanlardır. Deney çıktıları için şablonları `results/` altına kopyalayın. Uygulanmayan alanları boş bırakın. Sayısal sıfır, ölçülmüş bir değerdir.

| Dosya | Bir satırın anlamı |
|---|---|
| sessions.csv | Bir blokta uygulanan eylem, seçim kaynağı, öneriler, kural, güven değişimi, ödül, tahmin hatası ve gerekçe. `sleep_before/after` uyku baskısını, `fatigue_before/after` fiziksel yorgunluğu, `cognitive_before/after` bilişsel yorgunluğu gösterir. |
| decisions.csv | Bir denemede bir konum için hatırlanan hareket. Boş hareket yanıtı atlamayı gösterir. |
| feedback.csv | Deneme ve konum bazında hata türü ve verilen ipucu |
| memory.csv | Bir blokta konuma bağlı önceki ve sonraki bellek kuvveti (0–1) ve kararlılık kanıt sayısı (0–6) |
| probes.csv | Ölçüm kimliği, doğru sayısı, toplam konum ve oran, 0–1 |
| performances.csv | T5 ile aynı doğru sayısı, toplam ve oran, ayrıca sahne öncesi fiziksel yorgunluk, bilişsel yorgunluk ve uyku baskısı |
