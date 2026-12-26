# Ortak ortam arayüzü

Bu sözleşme üç ajanın aynı simülasyon kurallarıyla çalışmasını sağlar. Karar
mekanizması ve Q güncellemeleri ortamın parçası değildir.

## Bir turun takvimi

| Slot | Saat | Ortak eylem |
|---|---|---|
| 0–1 | 0–1 | Kendi koreografisini gözlemleme |
| 2–3 | 1–2 | Bağımsız tam deneme ve referansla kendi kendine kontrol |
| 4–7 | 2–4 | Eğitmenli tam deneme ve düzeltme |
| 8–95 | 4–48 | Serbest veya ortak sabit program |
| 96 | 48 | Zorunlu, ipucusuz sahne performansı |

İlk iki saat bağımsız inceleme, sonraki iki saat eğitmenli çalışmadır. Dört
hazırlık saati bütün ajanlar için aynı ve zorunludur. Eğitmenli bloklar sıra
hatası, atlama, yanlış tekrar ve bütünleştirme üzerine odaklanır. İlgili hatalara
daha yüksek düzeltme katsayısı uygulanır. Bağımsız denemeler eğitmen desteği
almaz; denemeden sonra ortak referansla kendi kendine kontrolü temsil eder.

## Deney yürütücüsünün kullanımı

Python 3.10 veya üstü. Harici paket gerektirmez.

```python
from environment import DanceEnvironment

environment = DanceEnvironment(seed=404, condition="free")
observation = environment.reset()

while observation is not None:
    if len(observation.allowed_actions) == 1:
        action = observation.allowed_actions[0]  # zorunlu veya sabit eylem
    else:
        action = policy.choose(observation)      # ajan modülünün sorumluluğu
    result = environment.step(action)
    # Yalnızca izinli feedback ve public observation politikaya iletilir.
    # Son serbest kararın terminal güncellemesi completed_round ile işlenir.
    observation = result.observation

evaluation = environment.evaluation()
```

Yukarıdaki `policy` ajanın kendi uygulamasıdır. Her ajan için bağımsız ortam
oluşturun. `condition="fixed"` iken seçim politikası atlanır. Aynı tohumdaki
eşlenmiş koşular aynı geri çağırma rastgeleliğini kullanır.

### Observation

| Alan | Açıklama |
|---|---|
| round_id, slot, clock_s | Tur, blok, koşu başlangıcından geçen saniye |
| remaining_blocks | Performansa kalan 30 dakikalık bloklar |
| fatigue | Fiziksel yorgunluk (F) |
| cognitive_fatigue | Bilişsel yorgunluk (C) |
| sleep_pressure | Uyku baskısı (S) |
| last_accuracy | Son geri bildirimli tam denemenin doğruluğu veya None |
| repeated_error | Son üç tam denemede tekrar eden hata konumu veya None; 1 tabanlı |
| previous_action, action_streak | Önceki eylem ve ardışık sayısı |
| blocks_since_full_run | Son geri bildirimli tam denemeden beri geçen bloklar veya None |
| allowed_actions | Bu blokta izin verilen eylemler |

### StepResult

- `observation`: Sonraki durum; koşu bittiyse None.
- `feedback`: İzinli geri bildirim. Tam denemede doğru sayısı, toplam, doğruluk
  ve hata konumları; eğitmenli blokta odak ve ipucu; hedefli provada çalışılan
  çift; performans bitince sahne doğruluğu. İzleme, zihinsel tekrar, dinlenme
  veya uykuda None. Hedefli prova son tam deneme doğruluğunu değiştirmez.
- `completed_round`: Sahne tamamlandıysa tur numarası, aksi halde None. A2 ve
  A3 bu işaretle o turun terminal ödülünü işleyebilir. Sonraki turun
  observation'ı yeni tur durumudur, terminal hedefe dahil edilmez.
- `done`: Dördüncü performansın bitip bitmediği.

Ortam nesnesi deney yürütücüsüne aittir. Politikaya yalnızca observation ve
izinli feedback iletilir; Python iç alanları güvenlik sınırı değildir.
`evaluation()` ancak koşu tamamlanınca kullanılabilir: 388 blok kaydı,
24 ölçüm ve dört T5 performansı. Bloklar fiziksel/bilişsel yükü, uyku baskısını,
bellek kuvveti ve kararlılık kanıtlarının önce/sonra değerlerini ve varsa geri çağrılan yanıtları
içerir. Deney yürütücüsü bu kayıtları CSV çıktılarına dönüştürebilir.

## Öğrenme, unutma ve geri çağırma

- Her konumun saklanan hareket kimliği, 0–1 kuvveti, 0–6 arası kararlılık
  kanıtı (`stability_evidence`) ve son kararlılık kazanım zamanı vardır.
  Başlangıçta kimlik yok, kuvvet ve kararlılık kanıtı sıfırdır. Aynı hareketin
  farklı konumları ayrı izlerdir.
- Her blokta geçen süre için `M_decay = M * 2 ** (-hours / H)`.
  Yarı ömür `H = 48 + (120 - 48) * stability_evidence / 6` saattir. Tam
  kararlılığa ulaşmış izler dahi unutulabilir. Dinlenme/uyku ek bir unutma
  cezası yaratmaz; zaman geçişi bütün eylemlerde aynı şekilde uygulanır.
- Kararlılık kanıtı sadece mevcut kuvvet en az 0,80 iken, hareket kendi
  izinden başarıyla geri çağrıldığında ve son kazanımdan en az iki saat
  geçtiğinde artar (en çok altı). Gözlem, hedefli referans gösterimi, rastlantısal
  doğru yanıt, ara ölçüm ve sahne performansı kararlılık kazandırmaz. İlk
  kanıttan altıncıya en az 10 saat gerekir. Zihinsel tekrar doğru sıra
  anahtarına erişmeden kendi izinden geri çağırma bayrağını kullanır.
- İzinli gözlem veya düzeltme için `M_new = M_decay + alpha * (1-M_decay)`.
  Tam diziyi kapsayan bir blokta katsayı 30 / hareket sayısı ile ölçeklenir.
  Hedefli prova yalnızca seçilen komşu çifti güçlendirir, ölçeklenmez.
  Uyku baskısı 65'i aşarsa bütün öğrenme ve pekiştirme katsayılarına ayrıca
  `L(S) = 1 - 0.35 * ln(1 + 4*x) / ln(5)` çarpanı uygulanır; burada
  `x = max(0, (S-65)/35)`. Çarpan 0,65–1 aralığındadır. Kodlama ve
  pekiştirme etkisidir, geri çağırma olasılığına ikinci ceza değildir.
- Bir tam deneme veya zihinsel tekrar bloğunda bir temsilî geri çağırma üretilir.
  Bu, 30 dakikada gerçekleştirilen gerçek bütün-dizi tekrar sayısı ölçümü
  değildir. Hazırlık bloğu sonunda yük ve unutma güncellenir; ardından öğrenme
  ve deneme gerçekleşir. Sahne ise yük eklenmeden önce bir kez puanlanır.
- Geri çağırma yalnızca kodlanmış izlerden yapılır. Başarı olasılığı
  `strength * readiness` olur. Başarısız geri çağırma atlama veya daha önce
  kodlanmış komşu hareketin karışmasıyla temsil edilir. Rastlantısal doğru
  tekrarlar gerçek hedefe göre puanlanır. Zihinsel tekrar yalnızca başarıyla
  geri çağrılan izi güçlendirir; doğru cevap gösterilmez.
- Tam deneme sonrası yanlış/boş konumlar referansla düzeltilir; doğru cevaplar
  pekiştirilir. Eğitmenli blokta o bloğun odak türündeki hatalara daha yüksek
  katsayı uygulanır. T0–T4 ölçümleri eğitim izlerini değiştirmez, ayrı rastgele
  akış kullanır ve politikaya açıklanmaz.
- Dinlenme ve uyku yeni hareket öğretmez. Uyku için ek konsolidasyon bonusu
  yoktur. Her tur başında F=10, C=10, S=20 olarak yeniden oluşturulur.
  Konuma bağlı bellek, kararlılık, hata geçmişi ve prova sayaçları sıfırlanır.
  Sahne sonrası yük blok kaydında saklanır, sonraki tura taşınmaz; saat
  takvimle eşleşmek için ilerlemeye devam eder. Ajan strateji güncellemeleri
  ortam dışında korunabilir.

## Yapılandırma ve sınırlar

`data/actions.csv` eylem başına F/C değişimlerini; `config.json` üç hazır oluş
cezasını; `cognitive_parameters.csv` öğrenme katsayıları, uykuya bağlı öğrenme cezası, kararlılık ve yarı ömür parametrelerini tutar.
Gözlem ve zihinsel tekrar fiziksel yükü düşürürken bilişsel yükü artırır.
Uyanık bloklarda uyku baskısı artar, uykuda azalır. Sahne baskısı için bağımsız
bir uyku cezası eklenmez; sahne yükü fiziksel ve bilişsel yorgunluğu artırır.

65 eşiği, logaritmik eğri, %35 maksimum öğrenme cezası, 0,80 eşik kuvveti, iki saatlik aralık, altı kanıt ve 120 saatlik maksimum yarı ömür proje varsayımlarıdır. Tüm katsayılar pilot varsayımdır, insanlardan ölçülmüş model parametreleri
değildir. Gözlem katsayısı 0,08 olarak seçildi: pasif referans kodlaması,
başarıyla geri çağrılan tam prova izinden (0,10) ve geri bildirimli
düzeltmeden (0,16) daha küçük bir tek-blok kazanımı sağlar. Bu değer
[ayrı pilot kontrollerinde](PILOT_DEGERLENDIRME.md) incelendi. Üç ajan için aynıdır. Ana deneyden önce pilotlarla değerlendirilip
sabitlenmelidir. Sonuçlara göre seçilmemelidir.

## Kontrol

```bash
python3 -B check.py
python3 -B -m unittest -v test_environment
```

Sabit kontrol programının üç bağımsız aynı-tohumlu koşusu eşit olmalıdır.
Bu eşitlik bir teknik kontrol, ana hipotezin sonucu değildir.
