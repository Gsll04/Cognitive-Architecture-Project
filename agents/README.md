# Ajanlar nasıl çalışacak?

[Proje özeti](../README.md) · [Deney protokolü](../docs/PROTOCOL.md) · [Veri sözlüğü](../docs/DATA_DICTIONARY.md)

**Ekip incelemesine açık tasarım.** Bu belgede önerilen karar kuralları ve güncellemeler henüz kodlanmadı. A1'in kuralları şimdilik yalnızca bu tabloda tutuluyor. Ekip onayından sonra öncelik, eşik ve eylemler tek bir yapılandırmadan okunabilir. Çakışma çözümü, geçmiş takibi ve eylem seçimi Python tarafında uygulanacak.

## Aynı görevi üç farklı stratejiyle çözmek

| Ajan | Prova kararını nasıl verir? | Deneyimle ne değişir? |
|---|---|---|
| A1 · Açık kurallar | Öncelik sırasındaki ilk uygun kuralı izler. | Hareket belleği ve gözlediği hata geçmişi değişir. Strateji eşikleri sabit kalır. |
| A2 · Örtük öğrenme | Benzer koşullarda denediği eylemlerin beklenen getirilerini karşılaştırır. | Hareket belleği ve eylem değerleri güncellenir. |
| A3 · CoALA + CLARION | A1'in önerisini ve A2'nin öğrendiği eylem değerlerini birlikte değerlendirir. | Hareket belleği, eylem değerleri ve kural önerilerine duyulan güven güncellenir. |

**Herkesin seçtiği şey sıradaki yarım saatin nasıl kullanılacağıdır.** Örneğin “Hangi geçişi tekrar etmeliyim?” sorusu için ajan geçmiş geri bildirimden bir konum seçebilir. O konumdaki doğru hareket, ancak izin verilen çalışma sırasında gösterilir. Sahnede ajan kendi belleğinden her konum için tek cevap verir.

## Ortak gözlem ve eylemler

İlk iki saat bağımsız çalışma (iki gözlem ve iki kendi kendine deneme), sonraki iki saat dört eğitmenli bloktur. Bütün ajanlar bu dört saati aynı şekilde geçirir. [Ortak ortam arayüzü](../docs/ENVIRONMENT_API.md) uygulanmıştır; politikalar bu arayüzü kullanacaktır. Serbest koşulda kararlar 8–95. slotlarda verilir. Kontrol koşulunda aynı slotları [ortak program](../data/fixed_plan.csv) belirler. Her turda 96. slot performanstır. Hiçbir strateji performansı erteleyemez.

| Sembol | Ajanın erişebildiği bilgi |
|---|---|
| F | Fiziksel yorgunluk, 0–100. Yüksek değer daha fazla yorgunluk demektir. |
| C | Bilişsel yorgunluk, 0–100. Dikkat, fiziksel prova ve zihinsel tekrar ile artar; dinlenme ve uykuda azalır. |
| S | Uyku baskısı, 0–100. Yüksek değer daha fazla uyku ihtiyacı demektir. |
| L | Sahneye kalan yarım saat sayısı. Örneğin 95. slotta L = 1. |
| R | Bu turdaki en son geri bildirimli tam denemenin sıra doğruluğu, 0–1. Henüz yoksa bilinmiyor. |
| E | Bu turdaki son üç geri bildirimli tam denemede aynı konumda en az iki hata varsa o konum. En az iki deneme gerekir. Birden fazla adayda en sık hatalı, eşitlikte en küçük konum seçilir. |
| Geçmiş | Önceki eylem, aynı eylemin ardışık sayısı ve son tam denemeden beri geçen bloklar. |

T0–T4 ölçümleri, doğru sıra, gizli bellek kuvveti ve kararlılığı karar girdisi olamaz. T5 doğruluğu yalnızca performans bittikten sonra açıklanır. Hedefli prova, kendi başına R'yi değiştirmez. Yeni turda F, C ve S yeniden 10, 10 ve 20 olur; R, E, hareket belleği, kararlılık ve prova sayaçları sıfırlanır. A2 ve A3'ün strateji bilgisi (Q ve varsa kural güveni) tur değişiminde korunur. Önceki turdaki konumlar yeni dizinin cevapları olarak kullanılamaz.

| Eylem | Uygulama |
|---|---|
| observe | Referans diziyi yeniden izle. Yeni gözlemi ortak belleğe kaydet. |
| full_run | Diziyi baştan sona bellekten dene. Deneme sonunda geri bildirim al. |
| targeted | E ile seçilen geçişi çalış. E yoksa son tam denemedeki ilk hatalı konumu seç. Hata yoksa bu turda en az çalışılmış komşu çifti seç. Eşitlikte ilk çifti al. İlk konum hatalıysa ilk çifti, diğer konumlarda önceki hareketle birlikte hatalı konumu çalış. |
| recall | Diziyi zihinden hatırla. Doğru cevap gösterilmez. |
| rest | Fiziksel yükü düşür. Uyanık kalındığı için uyku baskısı artabilir. |
| sleep | Uyku baskısını ve yorgunluğu azalt. Her yarım saat sonunda yeniden karar ver. |

## A1 · Sabit kurallar

İlk eşleşmede durulur ve yalnızca bir eylem uygulanır. Değerler pilot önerileridir. F, C ve S için ortak ortamın ceza eşikleri ile A1'in müdahale eşikleri farklıdır. Bu gecikme A1'in fazla çalışmasına izin verir.

| Öncelik | Kural | Koşul | Eylem | Gerekçe |
|---|---|---|---|---|
| 1 | R01 | S ≥ 75 | sleep | Uyku ihtiyacı yüksekken yeni prova başlatma. |
| 2 | R02 | Önceki eylem sleep ve S > 20 | sleep | Her yarım saatte uyku ile prova arasında gidip gelmeyi önle. |
| 3 | R03 | F ≥ 80 veya C ≥ 75 veya önceki eylem rest ve (F > 55 veya C > 50) | rest | Fiziksel veya bilişsel yorgunluk yüksekken ara ver. |
| 4 | R04 | L = 1 | recall | Son yarım saatte fiziksel yük eklemeden sırayı hatırla. |
| 5 | R05 | R bilinmiyor veya son tam denemeden beri en az dört blok geçti | full_run | Eski geri bildirimle aynı kararı sürdürme. |
| 6 | R06 | R < 0,50 ve önceki eylem observe değil | observe | Dizinin çoğu hatalıysa önce bütünü yeniden gözlemle. |
| 7 | R07 | Önceki eylem observe veya targeted | full_run | İzleme ya da düzeltme sonrasında bütün diziyi yeniden sına. |
| 8 | R08 | E var | targeted | Aynı konumda tekrarlanan hatayı çalış. |
| 9 | R09 | R ≥ 0,90 ve önceki eylem recall değil | recall | Başarılı diziyi düşük fiziksel yükle tekrarla. |
| 10 | R10 | Diğer bütün durumlar | full_run | Tam prova yap ve yeni geri bildirim al. |

Eşikler dahil veya hariç yazıldığı biçimde uygulanır. Uykudan uyanma koşulu S ≤ 20, moladan dönüş koşulu F ≤ 55 ve C ≤ 50'dir. Üstteki bir kural hâlâ geçerliyse doğrudan provaya dönülmez. Zorunlu sahne anında bütün kurallar sona erer. Uykuya giriş ve çıkış eşiklerinin ayrılması tek bir uyku bloğundan sonra hemen yeniden çalışmaya dönülmesini engeller.

### Örnek kararlar ve sınır durumları

C belirtilmeyen örneklerde bilişsel yorgunluğun müdahale eşiğinin altında olduğu varsayılır.

| Durum | Sonuç | Neden? |
|---|---|---|
| F = 84, S = 76, L = 6 | R01 · sleep | Hem mola hem uyku gerekirken uyku önce gelir. |
| F = 30, S = 21, önceki eylem sleep | R02 · sleep | Uykuya devam edilir. S = 20 olduğunda R02 devreden çıkar. |
| F = 79, S = 60, L = 2, R = 0,72, E yok, önceki eylem full_run | R10 · full_run | Prova sonunda F = 86 olur. Sonraki slotta R03 dinlenme seçer. F = 77 ile sahneye çıkar. |
| F = 35, S = 42, L = 8, R = 0,70, E = 6, son eylem full_run | R08 · targeted | Altıncı konumdaki geçiş çalışılır. Sonrasında yeni tam deneme gerekir. |
| F = 35, S = 42, L = 1, R = 0,35 | R04 · recall | Son blok kuralı yeniden izleme kuralından önce gelir. |

Örnekler koşulları anlatır. Deney sonucu değildir. A1'in başarısız olmasını garanti eden özel bir ceza yoktur. Sabit stratejinin bazı koşullarda diğer ajanları geçmesi mümkündür.

## A2 · Deneyimden çalışma stratejisi öğrenme

Önerilen ilk sürüm tablo tabanlı Q-learning kullanır. Durum uzayını küçük tutmak için öneri: F veya C ortak uyarı eşiğine ulaştığında birleşik yorgunluk bayrağını yüksek, S'yi kendi uyarı eşiğine göre düşük/yüksek, L'yi son dört blok/diğer, R'yi bilinmiyor/düşük/orta/yüksek ve E'yi var/yok olarak kodlayın. Böylece ayrı bir C boyutu eklemeden her iki yorgunluk bilgisi karara katılır; bedensel ve bilişsel yük türünü ayrı ayırt etme kaybı ekipçe değerlendirilmelidir. R sınırları 0,50 ve 0,90'dır. Bu ayrım en çok 64 durum üretir. 352 serbest kararla bazı durumlar az ziyaret edilebilir. Ziyaret sayısını kaydedin ve öğrenmenin yakınsadığını varsaymayın.

1. Her bağımsız koşuda değerleri sıfırdan başlatın. Aynı koşunun dört turunda değerleri koruyun.
2. İzinli eylemler arasından 0,10 olasılıkla keşif yapın. Diğer durumlarda en yüksek Q değerini seçin. Eşitlikte tohumlu rastgele seçim kullanın.
3. Ödül yalnızca izinli geri bildirimden gelir. Tam deneme sonunda aynı turdaki önceki tam denemeye göre doğruluk farkını alın. İlk ölçümde ve geri bildirimsiz bloklarda anlık ödül sıfırdır. Performans bittikten sonra o turun doğruluğunu son serbest karara terminal ödülü olarak ekleyin. Sahne sırasında güncelleme yapmayın.
4. Önerilen öğrenme katsayısı 0,15 ve iskonto katsayısı 0,98'dir. Hedef, ödül ile sonraki izinli eylemlerin en yüksek Q değerinin iskonto edilmiş toplamıdır. Tur sonunda gelecek değer sıfırdır. Zorunlu veya sabit planlı eylemlere politika güncellemesi uygulamayın.

Sıfır anlık ödül uyku veya dinlenmenin faydasız olduğunu göstermez. Daha sonraki sonuçların etkisi önceki seçimlere gecikmeli ulaşabilir. Bu kısa deneyde etkinin hiç öğrenilememesi de mümkündür.

## A3 · CoALA çerçevesinde iki düzeyli karar

Üst düzey A1'in uygun kuralını önerir. Alt düzey A2 ile aynı durum, eylem, ödül ve öğrenme ayarlarından başlar. A3 kendi deneyimlerini kullanır. A2'nin öğrendiği tabloya erişemez.

**Birleştirme önerisi.** Her kuralın güvenini 0,50 ile başlatın. Keşif olasılığı A2 ile aynıdır. Keşif yapılmadığında kural güveni olasılığıyla açık öneriyi, kalan olasılıkla alt düzeyin en yüksek değerli seçimini uygulayın. İki düzey uyuştuğunda önerileri ve seçimi ayrı kaydedin. Uyuşma tek başına otomatikleşme kanıtı değildir.

Serbest seçimlerde uygulanan eylemin Q değerini kaynağına bakmadan güncelleyin. Güncellemeden önce hedef ile mevcut Q değerinin farkını δ olarak kaydedin. Yalnızca iki düzey farklı öneriler sunduğunda ve keşif dışında açık öneri seçildiğinde ilgili kuralın güvenini değiştirin. δ değerini −1 ile 1 arasına sınırlayıp 0,05 ile çarpın ve güvene ekleyin. Güven 0,10–0,90 aralığında kalır. Örneğin δ = −0,4 ise güven 0,50'den 0,48'e iner. Güven aynı koşunun turları arasında korunur. Bu değer, kuralın diğer seçenekten daha iyi olduğunu kanıtlamaz. Yalnızca seçilen eylemin beklenenden nasıl ayrıldığını yansıtır.

Bu öneri CLARION'ın iki düzeyinden esinlenen sadeleştirilmiş bir uyarlamadır. Tablo tabanlı alt düzey, özgün bağlantıcı ağın bütününü temsil etmez. Yeni kural çıkarma bu kapsamda yoktur.

## Bellek ve denetim

| CoALA bileşeni | Görevi |
|---|---|
| Çalışma belleği | Fiziksel ve bilişsel yorgunluk dahil güncel durum, son geri bildirim, üzerinde çalışılan hareket çiftleri |
| Episodik bellek | Geçmiş eylemler, algılanan hatalar ve alınan geri bildirim |
| Semantik bellek | Hareket kimlikleri, eylemlerin anlamı ve görev talimatları |
| Prosedürel bellek | Sabit kurallar, öğrenilmiş eylem değerleri veya ikisinin birleşimi |
| İç eylemler | Hatırlama, hata özeti çıkarma ve seçenekleri değerlendirme |
| Dış eylemler | Seçilen prova, dinlenme veya uyku bloğunu uygulama |
| Döngü | Gözlem → izinli bilgiyi geri çağırma → seçim → uygulama → geri bildirim → güncelleme |

Aynı hareket öğrenme mekanizması, deney takvimi ve ölçüm yöntemi üç ajan için de geçerlidir. Kontrol koşulunda politika seçimi atlanır. Ajanların kendilerine ait izleri korunur. Aynı girdi ve eşlenmiş gürültü altında kontrol sonuçları farklı çıkarsa önce veri sızıntısını, deneme sayısını ve rastgele sayı akışlarını inceleyin.
