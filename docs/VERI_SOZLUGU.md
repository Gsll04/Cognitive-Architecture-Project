# Veri sözlüğü

[Genel bakış](../README.md) · [Protokol](PROTOKOL.md)

CSV dosyaları UTF-8 ve virgül ayrımlıdır. Süreler `_s` ile saniye, `_h` ile saat cinsinden verilir. Tur ve hareket sırası 1'den, kare ve yarım saatlik blok (`slot`) 0'dan başlar. `end_exclusive` aralığa dahil edilmez.

## data/ altındaki girdiler ve üretilen tablolar

| Dosya | İçerik |
|---|---|
| sources.csv | Kaynak dosya adı, SHA-256 özeti, kare sayısı, kullanılan alan ve doğrulama durumu |
| motions.csv | Parça kimliği, kaynak kare aralığı, saniyedeki kare sayısı, uzuv hızı ve hız çeyreği |
| frames.csv | Her parça için 180 kare, her kare için 17 eklemin x, y, z koordinatları |
| motion_qc.csv | Parça başına kare değişimleri ve gövde ölçeği |
| choreography.csv | Tur, konum, saniye aralığı, hareket kimliği ve bölüm. Değerlendiricinin cevap anahtarı |
| transitions.csv | Ardışık konumlar, hareketler, konum ve hız farkları. `native=1` kaynakta kesintisiz devam eden geçişi belirtir. |
| preview_qc.csv | 67 yapay geçişin önizleme aralığı ve yumuşatma sonrası en büyük kare farkı |
| rounds.csv | Turun başlangıç ve sahne zamanı, süre, adım, farklı hareket ve farklı geçiş sayısı |
| schedule.csv | Her turda 96 hazırlık bloğu ve bir performans. `global_start_s` koşu başlangıcına göredir. |
| agents.csv | A1, A2, A3 kimlikleri ve strateji adları. Kural önerileri [ayrı belgede](../agents/README.md) tutulur. |
| actions.csv | Yarım saatlik eylem başına fiziksel yorgunluk değişimi. Sahne yükü süreyle hesaplanır. |
| config.json | Serbest eylemler, ortak uyarı eşikleri, en yüksek hatırlama kayıpları ve sahne yükü |
| physical_parameters.csv | Başlangıç yorgunluğu, 0–100 |
| sleep_parameters.csv | Başlangıç uyku baskısı, 0–100 ve uyku ile uyanıklığın zaman sabitleri |
| cognitive_parameters.csv | Önerilen çalışma belleği kapasitesi (4 birim) ve hareket izinin yarı ömrü (48 saat). Kapasite sınırı henüz uygulanmıyor. |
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
| sessions.csv | Bir blokta uygulanan eylem, seçim kaynağı, öneriler, kural, güven değişimi, ödül, tahmin hatası ve gerekçe. `sleep_before/after` uyku baskısını, `fatigue_before/after` fiziksel yorgunluğu gösterir. |
| decisions.csv | Bir denemede bir konum için hatırlanan hareket. Boş hareket yanıtı atlamayı gösterir. |
| feedback.csv | Deneme ve konum bazında hata türü ve verilen ipucu |
| memory.csv | Bir blokta bir konumun önceki ve sonraki bellek kuvveti, 0–1 |
| probes.csv | Ölçüm kimliği, doğru sayısı, toplam konum ve oran, 0–1 |
| performances.csv | T5 ile aynı doğru sayısı, toplam ve oran, ayrıca sahne öncesi yorgunluk ve uyku baskısı |
