# LLM Öneri Arayüzü ve Deney Kayıt Formatı (4. Kişi)

Bu belge, **A3 (CoALA + CLARION + LLM)** ajanının LLM modülüyle nasıl konuşacağını ve deney sonuçlarının hangi formatta kaydedileceğini tanımlar. 3. kişi, LLM modülü tamamlanmadan bu arayüze göre A3 kodunu yazabilir.

---

## 1. Kullanılacak Model ve Temel Kurallar
- **Model:** Ollama üzerinden yerel `qwen2.5:3b` (tamamen ücretsiz, çevrimdışı ve tekrarlanabilir).
- **Tutarlılık:** `temperature = 0.0` kullanılarak aynı durumda tutarlı öneriler alınır.
- **Ne zaman çağrılır?** Yalnızca A3 ajanının serbest karar slotlarında (`schedule = "free"`).
- **Veri sızıntısı önlemi:** LLM'ye doğru koreografi sırası, gizli bellek kuvveti (T0–T4) veya final sahne sonuçları **kesinlikle gönderilmez**.
- **Hata durumunda (Fallback):** Ollama kapalıysa, zaman aşımı (timeout) olursa veya LLM izinli olmayan bir eylem önerirse fonksiyon `None` döndürür. Bu durumda A3 kendi kural + Q-Learning mekanizmasıyla kesintisiz devam eder.

---

## 2. Fonksiyon Arayüzü (3. Kişi Nasıl Çağıracak?)

4. kişi `llm/advisor.py` içinde şu fonksiyonu sağlayacaktır:

```python
recommend_action(
    observation: dict,
    history: list[dict],
    allowed_actions: tuple[str, ...]
) -> dict | None
```

### A3 İçinde Örnek Kullanım (3. Kişi İçin)
```python
from llm.advisor import recommend_action

llm_result = recommend_action(obs_dict, recent_history, allowed)

if llm_result is not None:
    suggested_action = llm_result["action"]
    # Hibrit karar mekanizmasına öneriyi dahil et
else:
    # LLM yanıt veremedi -> Sadece Kural + Q-Learning ile devam et
    pass
```

---

## 3. LLM'ye Gönderilecek Veriler (Girdi)

### 3.1. `observation` (Ajanın o anki durumu)
| Alan | Tip | Açıklama |
|---|---|---|
| `round_id` | `int` | Bulunulan tur (1–4) |
| `slot` | `int` | Mevcut yarım saatlik blok (8–95) |
| `slots_left` | `int` | Sahneye kalan yarım saat sayısı |
| `fatigue` | `float` | Fiziksel yorgunluk (0–100) |
| `sleep_pressure` | `float` | Uyku baskısı (0–100) |
| `last_accuracy` | `float \| None` | Bu turdaki son tam deneme doğruluğu (0–1, yoksa `None`) |
| `recurring_error` | `int \| None` | Tekrarlanan hatalı konum (yoksa `None`) |
| `blocks_since_full_run` | `int` | Son tam denemeden beri geçen blok sayısı |

**Örnek `observation`:**
```json
{
  "round_id": 1,
  "slot": 12,
  "slots_left": 84,
  "fatigue": 45.0,
  "sleep_pressure": 38.5,
  "last_accuracy": 0.72,
  "recurring_error": 6,
  "blocks_since_full_run": 2
}
```

### 3.2. `history` (Son 5 kararın özeti)
```json
[
  {"slot": 10, "action": "full_run", "accuracy": 0.72},
  {"slot": 11, "action": "targeted", "accuracy": null}
]
```

### 3.3. `allowed_actions` (O slotta izinli eylemler)
```python
("observe", "full_run", "targeted", "recall", "rest", "sleep")
```

---

## 4. LLM'den Alınacak Veri (Çıktı)

Başarılı bir çağrıda şu sözlük döner:
```json
{
  "action": "targeted",
  "reason": "6. konumda tekrarlanan hata var ve yorgunluk düşük.",
  "model": "qwen2.5:3b",
  "latency_ms": 420
}
```

**Hata / Zaman Aşımı / Geçersiz Eylem Durumunda:**
```python
None
```

---

## 5. Deney Kayıt Formatı (`results/<run_id>/summary.csv`)

Deney yürütücüsü `A1`, `A2`, `A3 (LLM kapalı)` ve `A3 (LLM açık)` koşullarını ortak tohumlarla (hedef: 5 seed) çalıştırıp her tur sonunda aşağıdaki sütunları CSV olarak kaydeder:

| Sütun | Açıklama |
|---|---|
| `run_id` | Deney koşusu kimliği |
| `condition` | `A1`, `A2`, `A3_no_llm`, `A3_with_llm` |
| `agent` | Ajan adı (`A1`, `A2`, `A3`) |
| `llm_enabled` | `true` / `false` |
| `seed` | Ortak rastgelelik tohumu |
| `round_id` | Tur numarası (1–4) |
| `sequence_accuracy_pct` | **Ana ölçüt:** Doğru sırada hatırlanan hareket oranı (%) |
| `total_practice_slots` | Toplam prova bloğu sayısı (`observe`, `full_run`, `targeted`, `recall`) |
| `total_rest_slots` | Toplam dinlenme bloğu sayısı (`rest`) |
| `total_sleep_slots` | Toplam uyku bloğu sayısı (`sleep`) |
| `pre_show_fatigue` | Sahneye çıkmadan önceki yorgunluk değeri |
| `pre_show_sleep_pressure` | Sahneye çıkmadan önceki uyku baskısı |
| `llm_calls` | Toplam LLM çağrı sayısı |
| `llm_used_count` | LLM önerisinin geçerli dönüp kullanıldığı sayı |
| `llm_fallback_count` | LLM hatası/zaman aşımı nedeniyle fallback yapılan sayı |
