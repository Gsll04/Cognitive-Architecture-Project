# Prova kararları ve sıra doğruluğu

[Genel bakış](../README.md) · [Ajan kararları](../agents/README.md)

## Karşılaştırma

Aynı sürede farklı çalışma stratejileri hareket sırasının hatırlanmasını nasıl etkiler? Karşılaştırılan unsur, yarım saatlik çalışma kararının nasıl verildiğidir. Hareket belleğini güncelleyen yöntem üç ajanda ortak olacaktır.

## CoALA bileşenlerinin dans görevindeki karşılığı

Her serbest blokta ajan durumunu gözlemler, geçmiş denemelerden ilgili bilgileri hatırlar, izinli eylemleri değerlendirir ve seçtiği eylemi uygular. Ortamın verdiği geri bildirim sonraki karara taşınır.

| Bileşen | Ajanın kullandığı bilgi veya yaptığı işlem |
|---|---|
| Çalışma belleği | Fiziksel ve bilişsel yorgunluk, uyku baskısı, kalan süre, son tam denemenin doğruluğu ve tekrarlanan hata konumu |
| Episodik bellek | Bu turda hangi blokta ne çalışıldığı ve hangi konumlarda hata yapıldığı |
| Semantik bellek | Hareket kimliklerinin anlamları, görev talimatları ve izinli eylemler |
| Prosedürel bellek | A1'de çalışma kuralları, A2'de öğrenilen eylem değerleri, A3'te ikisi ve kurallara duyulan güven |
| İç eylemler | Son denemeleri hatırlama, tekrarlanan hatayı bulma ve seçenekleri karşılaştırma |
| Dış eylemler | İzleme, tam prova, hedefli prova, dinlenme veya uyku bloğunu uygulama |

Zihinsel tekrar bir iç eylemdir. Ortam bu seçime de yarım saat ayırır. Hiçbir bellek bileşeni sahnede cevap anahtarına erişim sağlamaz.

## A3'te CLARION'ın iki karar düzeyi

- **Üst düzey (açık kurallar)** A1'in öncelik tablosunda ilk karşılanan koşulu bulur. Örneğin uyku baskısı 75'e ulaştığında uyumayı önerir. Kurallar bir sonraki yarım saatin nasıl kullanılacağını belirler.
- **Alt düzey (örtük öğrenme)** A3'ün kendi deneyimlerinden öğrendiği Q değerlerini karşılaştırır. Benzer bir durumda en yüksek beklenen getiriyi hangi eylem taşıyorsa onu önerir. Bu projede tablo tabanlı Q-learning, CLARION'ın örtük düzeyinin sadeleştirilmiş bir uyarlamasıdır.

Örneğin üst düzey uyku, alt düzey tam prova önerebilir. Keşif yapılmayan bir blokta uyku kuralına duyulan güven 0,60 ise ajan %60 olasılıkla uyur, %40 olasılıkla tam prova yapar. Seçilen eylemin Q değeri güncellenir. Öneriler farklıysa ve ajan keşif dışında açık kuralı izlediyse, gerçekleşen öğrenme hedefi ile önceki beklenti arasındaki fark kuralın güvenini de değiştirir. İki öneri ve uygulanan eylem ayrı kaydedilir.

Bu mekanizma henüz tasarım aşamasındadır. [Karar kuralları ve güncelleme ayrıntıları](../agents/README.md) ile [kuramsal kaynaklar](KAYNAKLAR.md) ayrı belgelerde yer alır.

## Deney öncesi hipotez ve başarı ölçütü

**H1.** Serbest koşulda A3'ün ortalama sıra doğruluğu hem A1'den hem A2'den yüksek olacaktır.

1. Her sahne konumu için bir hareket kimliği alın. Boş cevap `None` sayılır. Yalnızca doğru konumdaki doğru kimlik puan alır. Örneğin A–B–A hedefine A–boş–A yanıtı 2/3 puan alır.
2. Her koşu için dört performans oranının aritmetik ortalamasını alın. Uzun finalin ağırlığını artırmayın.
3. Her tohumda A3−A1 ve A3−A2 farklarını ayrı hesaplayın. 30 eşleşmenin ortalama farklarını yüzde puan olarak ve her iki farkın dağılımıyla raporlayın.
4. İki ortalama fark da pozitifse H1 yön bakımından desteklenir. Eşitlik veya ters yönde fark varsa desteklenmez. Bu ölçüt tek başına istatistiksel anlamlılık göstermez.

**Teknik kontrol.** Sabit koşulda seçim ve strateji güncellemeleri atlanır. Aynı tohum için üç ajanın gözlemleri, hareket belleği, durumları ve cevapları aynı olmalıdır. Bir fark çıkarsa ana deneyi yorumlamadan önce nedeni bulunmalıdır. Bu eşitlik H1 için kanıt sayılmaz.

## Koreografi koşulu

Her turda bütün ajanlar aynı geliştirilmiş koreografiyi kullanır. Önceki dizilim ve rastgele permütasyonlar ayrı bir koreografi üretim karşılaştırması içindir; ana deneyde ek ajan koşulu değildir. Dört turun grup tekrarları, süreleri ve hareket çeşitliliği değişmez. Hareket yoğunluğu ve motifler kompozisyon seçimini etkiler; ortamın öğrenme, unutma veya fiziksel yük katsayılarına eklenmez. [Koreografi algoritması ve ölçümleri](KOREOGRAFI.md).

## Uygulama sözleşmesi

- Bir koşu dört ayrı 48 saatlik hazırlık görevinden oluşur; takvim indeksi olarak toplam saat ilerler. Her turun başlangıcında F = 10, C = 10 ve S = 20 alınır. Yeni dizi için konuma bağlı bellek izleri, bellek kararlılığı ve hata geçmişi sıfırlanır. Performans sonrası yük kaydedilir ancak sonraki turun başlangıcına aktarılmaz. A2 ve A3'ün çalışma stratejisi deneyimi aynı koşuda devam eder.
- Her ajan kendi durum kopyasını kullanır. Aynı tohum için geri çağırma gürültüsünü tur, blok, deneme ve konuma göre eşleyin. Keşif ve kural seçimi için ayrı rastgele sayı akışları kullanın. Böylece bir ajanın fazladan seçim yapması sonraki hataların rastgeleliğini kaydırmaz.
- İlk dört saat zorunludur: iki gözlem, iki kendi kendine deneme ve dört eğitmenli blok. Sonraki 88 blokta her ajana aynı süre ve eylem başına aynı temsilî deneme bütçesi verilir. Tüm diziyi kapsayan öğrenme katsayısı 30 / hareket sayısı ile ölçeklenir; hedefli çalışma iki konuma odaklandığı için bu ölçek uygulanmaz. Seçimler değiştikçe toplam prova sayısı, F, C ve S değişebilir. Sabit programda bu fark oluşmamalıdır.
- Cevap anahtarını yalnızca ortam okur. İzleme ve öğretim sırasında izinli hareketler gösterilir. Tam deneme bitince doğruluk ve hata konumları açıklanır. Sahne sırasında ipucu, düzeltme veya yeniden deneme yoktur.
- Bellek izleri geçen süreyle zayıflar. Başarılı ve aralıklı geri çağırmalar ile kararlılık kazanıldıkça izin yarı ömrü 48 saatten en fazla 120 saate uzar. Uyku baskısı 65'i aşarsa blok sonunda yeni öğrenme katsayısı logaritmik olarak azalır; bu kodlama/pekiştirme etkisi, geri çağırmada kullanılan hazır oluş cezasından ayrıdır. Bu kurallar her ajanın hareket belleğine aynı şekilde uygulanır. Çalışma stratejisini temsil eden kurallar ve Q değerleri hareket izi değildir. Fiziksel ve bilişsel yorgunluk ile uyku baskısının ortak çarpanı geri çağırma olasılığına bir kez uygulanır. Puan sonradan düşürülmez.
- T0–T4 ölçümlerini 1, 4, 12, 24 ve 36. saatlerde durumun kopyası üzerinde alın. Bu ölçümler zaman tüketmez, uyandırmaz, geri bildirim vermez ve eğitim akışının rastgele sayılarını değiştirmez. T5 doğrudan 48. saatteki performanstır. Sahne yükünü puanlamadan sonra ekleyin.
- T0–T4 eğrileri, uyku ve prova süreleri ile sahne öncesi fiziksel ve bilişsel yorgunluk, ana sonucu yorumlamak için kaydedilir. Turlarda fiziksel başlangıç koşulları aynı olsa da koreografi, zorluk ve birikmiş strateji deneyimi değiştiğinden tur farkı tek başına strateji öğrenmesini göstermez.

## Uygulanan ortak bellek modeli ve pilot sınırı

[Ortam arayüzü ve parametreler](ENVIRONMENT_API.md), konuma bağlı öğrenmeyi, yanlış geri çağırma üretimini ve eylemlerin yorgunluk etkilerini açıklar. Kod, bir tam deneme veya zihinsel tekrar bloğunda bir temsilî geri çağırma üretir; fiziksel olarak kaç kez bütün koreografinin yapıldığını ölçtüğümüz anlamına gelmez. Dinlenme ve uyku sırasında bellek zayıflamaya devam eder. Uyku için ayrı konsolidasyon bonusu yoktur.

Ortak ortamın güncel katsayıları ayrı pilotlarda incelendi; sonuçlar [pilot değerlendirmesinde](PILOT_DEGERLENDIRME.md) açıklanır. Birim testleri ve tanısal programlar çalışır durumdadır, fakat gerçek ajan politikalarının entegrasyonu tamamlanmadı. AIST++ v1.0 dışlama kontrolü tamamlandı; seçilen 10 kaynak kaydı listede bulunmadı. Ana deney öncesinde ekip, koreografi sürümünü, ortak ortam parametrelerini, ajan eşiklerini ve Q/ödül güncelleme kurallarını kesinleştirmelidir. Son kararlar ve ana deneyde kullanılan dosya sürümü kaydedilmelidir. Pilot koşular ana sonuçlara eklenmemelidir. Hipotezi desteklemek amacıyla sonuç görüldükten sonra katsayı seçilmemelidir.
