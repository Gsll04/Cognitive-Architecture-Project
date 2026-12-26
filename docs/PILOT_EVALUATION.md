# Ortak ortam pilot değerlendirmesi — geliştirme geçmişi

## Amaç ve yöntem

Bu kontrol, ortak simülasyon ortamının davranışını değerlendirmek için yapıldı;
A1, A2 veya A3 politikaları çalıştırılmadı. Ana deneyin tohumlarından farklı
61000–61011 aralığındaki 12 pilot tohumu kullanıldı. Her koşu dört turdur.
Bir turdaki ilk iki saat bağımsız inceleme ve deneme, sonraki iki saat eğitmenli
çalışmadır. Senaryolar yalnızca sonraki 44 saatte değişir.

11 çalışma programında 132 bağımsız koşu ve 528 performans ölçüldü. Ek
duyarlılık kontrollerinde 144 alternatif-parametre koşusu ve 576 performans
ölçüldü; aynı pilot tohumları kullanıldı. Bu veriler ana deneyin parçası değildir.

## İlk pilot sonuçları (önceki ortam; gözlem katsayısı 0,12)

Aşağıdaki değerler 12 tohum ve dört turun eşit ağırlıklı ortalamalarıdır. F, C ve
S sahne öncesi fiziksel yorgunluk, bilişsel yorgunluk ve uyku baskısıdır; M konuma
bağlı bellek kuvvetlerinin ortalamasıdır. Yüzdeler gerçek dansçı ölçümü değil,
simülasyon çıktısıdır.

| Program | Doğruluk | M | F | C | S |
|---|---:|---:|---:|---:|---:|
| Sürekli tam prova | %39,0 | 0,934 | 100,0 | 100,0 | 98,5 |
| Sürekli zihinsel tekrar | %41,9 | 0,668 | 0,0 | 100,0 | 98,5 |
| Sürekli gözlem | %58,3 | 0,924 | 0,0 | 100,0 | 98,5 |
| Sürekli hedefli prova | %14,1 | 0,332 | 100,0 | 100,0 | 98,5 |
| Yalnız dinlenme | %26,6 | 0,292 | 0,0 | 0,0 | 98,5 |
| Yalnız uyku | %30,9 | 0,290 | 0,0 | 0,0 | 0,0 |
| Dengeli sabit program | %71,2 | 0,698 | 0,0 | 0,0 | 18,1 |
| Dengeli, uyku yerine dinlenme | %61,9 | 0,699 | 0,0 | 0,0 | 98,5 |
| Dengeli, tam prova yerine gözlem | %70,9 | 0,692 | 0,0 | 0,0 | 18,1 |
| Dengeli, gözlem yerine tam prova | %71,5 | 0,699 | 0,0 | 0,0 | 18,1 |
| Dengeli, hedefli prova yerine tam prova | %77,3 | 0,767 | 0,0 | 0,0 | 18,1 |

Sürekli uyku, dinlenme veya prova gibi uç programlar gerçekçi aday çalışma
planları önerisi değil, mekanizmaların tanısal kontrolüdür.

### Mekanizma kontrolleri

- Tam prova fiziksel ve bilişsel yorgunluğu 100'e çıkarırken, yalnız zihinsel
  tekrar ve gözlemde fiziksel yorgunluk 0'a düşüp bilişsel yorgunluk 100'e
  ulaştı.
- İlk turda yalnız dinlenme/uyku programlarının ilk dört saat sonundaki ve
  sahne öncesindeki bellek izleri birbirine eşitti. 44 saat boyunca yeni
  öğrenme olmayınca izler aynı unutma kuralına göre zayıfladı. Turlar ilerledikçe
  taşınan fiziksel/bilişsel durumlar farklı olduğu için ortak hazırlık
  bloklarının öğrenme sonuçları da farklılaşabilir.
- Dengeli program ve uykuyu dinlenmeyle değiştiren program aynı sayıda
  öğrenme eylemi uyguladı. Uyku baskısı ve geri çağırma hazır oluş seviyesi
  değişti. Eşlenmiş tohum ve tur üzerinden ortalama doğruluk farkı +9,23 yüzde
  puandı (48 eşleşmenin 47'sinde pozitif, birinde eşit). Bu fark yalnızca
  tanımlanan uyku modeline ilişkin bir pilot bulgudur.
- Dengeli programın tur doğrulukları sırasıyla %78,6, %74,6, %69,5 ve %61,9
  oldu. Tur farklarının tamamı dizi uzunluğuna atfedilemez; önceki turdan
  taşınan fiziksel/bilişsel durumlar ve koreografi de değişmektedir.
- Bütün tanısal doğrulamalar geçti.

### İki önemli tasarım gözlemi

Dengeli programda tam prova yerine gözlem yapmak varsayılan 0,12 gözlem
katsayısıyla benzer doğruluğa ulaştı. Tam prova, gözlemden farklı olarak
tam sıra performansı ve hata geri bildirimi sağlıyor. Yine de gözlemin
öğrenme katsayısı önemli bir proje varsayımıdır.

Dengeli programda hedefli prova bloklarının tamamını tam provaya çevirmek
ortalama doğruluğu artırdı. Hedefli prova iki konumu güçlendirirken tam prova
bütün diziyi kapsıyor; sabit program hedefli eylemi ihtiyaç durumuna göre
seçmiyor. Bu gözlem, hedefli provanın belirli bir tekrarlanan hatayı düzeltmede
yararsız olduğunu göstermez. Stratejik hedefli prova ancak ajan politikaları
uygulandığında değerlendirilebilir. Sırf bir politikanın sonucunu iyileştirmek
için hedefli prova katsayısını artırmamak gerekir.

## Tek parametreli duyarlılık kontrolleri

Diğer varsayılanlar sabit tutularak aynı pilot tohumlarıyla değişkenler ayrı
ayrı değiştirilmiştir. Bu denemeler yalnız bellek yapılandırmasını geçici
olarak değiştirir; kaynak yapılandırma dosyası değiştirilmez.

| Değişen parametre | Düşük | Varsayılan | Yüksek | Dengeli program doğruluğu (düşük / varsayılan / yüksek) |
|---|---:|---:|---:|---|
| Gözlem öğrenme katsayısı | 0,08 | 0,12 | 0,16 | %69,9 / %71,2 / %72,7 |
| Hedefli prova katsayısı | 0,20 | 0,25 | 0,30 | %71,0 / %71,2 / %71,4 |
| Unutma yarı ömrü (saat) | 36 | 48 | 60 | %65,9 / %71,2 / %74,6 |

Tam prova yerine gözlem yapan program için gözlem katsayısı 0,08, 0,12 ve
0,16 olduğunda doğruluk sırasıyla %64,5, %70,9 ve %75,1 oldu. Bu hassasiyet,
gözlem ve aktif prova arasındaki öğrenme farkının varsayımsal katsayıya bağlı
olduğunu gösterir.

## Karar ve sınırlar

İlk pilot 0,12 gözlem katsayısıyla çalıştırıldı. Aktif geri çağırmanın pasif
referans kodlamasından daha büyük tek-blok öğrenme kazanımı sağlaması
tasarım varsayımı olarak seçildi. Bu nedenle gözlem katsayısı 0,08'e
indirildi; doğru tam prova katsayısı 0,10, düzeltici geri bildirim 0,16,
hedefli prova 0,25 ve yarı ömür 48 saat olarak korundu. Bu seçim insanlardan
ölçülmüş bir değer değildir; ana deneyden önce ekipçe kesinleştirilmelidir.
Alternatif parametreler A1/A2/A3 sonuçları görüldükten sonra seçilmemelidir.

Programlardan hiçbiri gerçek ajan politikası değildir. Çıktılar H1'i test etmez,
insan öğrenme hızını veya fiziksel/bilişsel yorgunluk eşiklerini doğrulamaz.
Amaç yalnızca iç mekanik tutarlılığı ve modelin varsayımlara olan duyarlılığını
incelemektir.

## Önceki ortamın ikinci pilot kontrolü (gözlem katsayısı 0,08)

Değişiklikten sonra aynı 11 program ve 12 pilot tohumu tekrar çalıştırıldı:
132 koşu, 528 performans. Ayrıca güncel yapılandırma için 144
alternatif-parametre koşusu ve 576 performans üretildi.
Mevcut veri kontrolleri, 16 birim testi ve pilot mekanizma kontrolleri başarılı.

| Program | İlk 0,12 | Güncel 0,08 |
|---|---:|---:|
| Sürekli tam prova | %39,0 | %39,0 |
| Sürekli zihinsel tekrar | %41,9 | %41,6 |
| Sürekli gözlem | %58,3 | %56,0 |
| Sürekli hedefli prova | %14,1 | %13,4 |
| Yalnız dinlenme | %26,6 | %25,9 |
| Yalnız uyku | %30,9 | %29,7 |
| Dengeli sabit program | %71,2 | %69,9 |
| Dengeli, uyku yerine dinlenme | %61,9 | %59,9 |
| Dengeli, tam prova yerine gözlem | %70,9 | %64,5 |
| Dengeli, gözlem yerine tam prova | %71,5 | %71,4 |
| Dengeli, hedefli prova yerine tam prova | %77,3 | %76,7 |

Güncel dengeli programın tur ortalamaları %78,3, %72,5, %68,3 ve %60,3 oldu.
Aynı öğrenme programında uyku yerine dinlenme uygulanınca ortalama doğruluk
9,95 yüzde puan daha düşüktü; eşlenmiş 48 tohum-tur karşılaştırmasının
tamamında uyku içeren programın doğruluğu daha yüksekti. Dengeli programda
hedefli prova katsayısının 0,20–0,30 aralığı %69,7–%70,1 doğruluk, yarı
ömrün 36–60 saat aralığı %63,9–%73,2 doğruluk verdi.

Bu kontroller yeni değerlerin mekanik davranışını gösterir. Parametre
seçimi, ana hipotezde bir ajanın diğerinden daha başarılı olacağını
garanti etmez. Son pilotta da ajan politikaları çalıştırılmamıştır.

## Adaptif bellek ve tur sıfırlama pilotu (güncel ortam)

Önceki iki pilotun ortamında sabit 48 saatlik yarı ömür kullanılıyordu; fiziksel
ve bilişsel durum turlar arasında taşınıyordu. Güncel ortamda üç değişiklik
birlikte uygulandı:

1. 65 üstündeki uyku baskısının öğrenme katsayılarına logaritmik etkisi
   (en fazla %35 düşüş).
2. Bellek kuvvetinden ayrı kararlılık kanıtları: kuvvet en az 0,80 iken
   kendi izinden başarılı geri çağırma ve en az iki saat aralık. En çok altı
   kanıt, 48–120 saat arası yarı ömür. Hiçbir iz unutulmaz hale gelmez.
3. Her tur başlangıcında F=10, C=10, S=20; hareket belleği ve kararlılık
   sıfırlanır. Strateji öğrenmesi ajan tarafında korunabilir. Bu sıfırlama
   gerçek bir toparlanma süresini değil, ortak deney başlangıcını temsil eder.

Aynı 11 program ve 12 ayrı pilot tohumu tekrar kullanıldı: 132 koşu, 528
performans. Ek duyarlılık kontrolü, 20 alternatif parametre-program
birleşimi × 12 pilot tohumu ile 240 koşu ve 960 performans içeriyor.
Varsayılan değerler korunmuştur.

| Program | Önceki doğruluk | Güncel doğruluk | Güncel M | Maksimum kararlılığa ulaşan konum oranı |
|---|---:|---:|---:|---:|
| Sürekli tam prova | %39,0 | %41,3 | 0,957 | %100,0 |
| Sürekli zihinsel tekrar | %41,6 | %40,8 | 0,631 | %7,6 |
| Sürekli gözlem | %56,0 | %54,6 | 0,844 | %0,0 |
| Sürekli hedefli prova | %13,4 | %13,8 | 0,311 | %0,0 |
| Yalnız dinlenme | %25,9 | %26,1 | 0,279 | %0,0 |
| Yalnız uyku | %29,7 | %29,7 | 0,279 | %0,0 |
| Dengeli sabit program | %69,9 | %71,8 | 0,703 | %10,9 |
| Dengeli, uyku yerine dinlenme | %59,9 | %58,3 | 0,648 | %5,9 |
| Dengeli, tam prova yerine gözlem | %64,5 | %64,8 | 0,627 | %1,7 |
| Dengeli, gözlem yerine tam prova | %71,4 | %73,9 | 0,729 | %20,9 |
| Dengeli, hedefli prova yerine tam prova | %76,7 | %82,1 | 0,813 | %43,8 |

Sürekli tam prova, ilk dört saati izleyen 44 saatlik uç çalışma programıdır;
bu programın bütün konumları maksimum kararlılığa getirmesi, kısa sürede
kalıcılaşma anlamına gelmez. Bu sırada sahne öncesi F=C=100 olduğu için
ortalamada yalnızca %41,3 doğruluk sağlandı. Sürekli gözlem güçlü izler
oluşturdu ancak kanıt kazanmadı. Dengeli programda yüksek kararlılık bütün
konumlarda gerçekleşmedi; bu, kararlılık ölçütünün bellek kuvvetinden ayrı
bir koşul olduğunu gösterir.

Güncel ortamda aynı pilot tohumu ve tur için tüm programların ilk dört saat
sonundaki ortalama bellek kuvveti eşittir. Uyku ve dinlenme arasındaki
eşlenmiş güncel karşılaştırmada aynı öğrenme eylem sayısıyla dengeli program
ortalama 13,45 yüzde puan daha yüksek doğruluk verdi (48 eşleşmenin tamamı
pozitif). Önceki ortamın 9,95 puanlık farkıyla doğrudan nedensel bir
karşılaştırma yapılamaz çünkü üç mekanizma birlikte değişti.

Ek duyarlılık kontrollerinde maksimum öğrenme cezası %20 / %35 / %50
olduğunda uykusuz dengeli programın doğruluğu %60,8 / %58,3 / %56,1 oldu.
Maksimum yarı ömür 96 / 120 / 144 saat olduğunda dengeli programın
doğruluğu %71,4 / %71,8 / %72,0 oldu. Her iki parametre de başlangıçta
seçilen değerinde bırakıldı; bu bulgular insan davranışı kalibrasyonu
veya H1 testi değildir.

Pilot CSV çıktılarında ayrıca kararlılık kanıtı ortalaması,
maksimum kararlılığa ulaşan konum oranı ve 44 saatlik süreçteki öğrenme
eylemlerinin ortalama öğrenme verimi yer alır. Yeni mekanizmalar dahil
25 birim testi ve tanısal pilot kontrolleri başarılıdır.

## Son koreografiyle pilot doğrulaması

Koreografi üretimi son biçimine ulaştığında ortam katsayıları değiştirilmeden aynı pilot tekrarlandı. `results/pilot-final-choreography/` altında 528 performans satırı, 11 program özeti ve 30 duyarlılık özeti bulunur. Duyarlılık özetlerinin 10'u varsayılan, 20'si alternatif parametre-program birleşimidir. Üç CSV dosyası da önceki `results/pilot-memory-v2/` çıktılarıyla bayt düzeyinde eşittir. Bu, bu ölçümlerde son koreografi değişikliğinden kaynaklanan bir fark gözlenmediğini gösterir; hareketin görsel akışı veya insan öğrenmesi hakkında sonuç vermez. A1, A2 ve A3 çalıştırılmadı.

26 Aralık 2026 değerlendirmesinde `check.py` ve dokuz koreografi, 25 ortam birim testi yeniden çalıştırıldı; 34 testin tamamı geçti. Bu sonuçlar teknik teslim kanıtıdır. Ana deney öncesinde parametreler ve koreografi cevap anahtarı ekipçe sabitlenmelidir.

## Yeniden çalıştırma

Betiği repo kökünde Python 3.10 veya üzeriyle çalıştırın:

```bash
python3 -B pilot_environment.py --sensitivity --output results/pilot-final-choreography
```

Bu komutun çıktıları Git tarafından dışlanan `results/pilot-final-choreography/` klasöründe
`performances.csv`, `summary.csv` ve `sensitivity.csv` olarak üretilir.
