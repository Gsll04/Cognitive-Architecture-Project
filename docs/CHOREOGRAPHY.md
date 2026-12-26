# Koreografi üretimi

## Veri ve deney tasarımı

10 AIST++ kaydından türetilen 40 hareket parçası (180 kare/3 saniye) kullanılır. Kaynağında kesintisiz iki komşu parça bir altı saniyelik grup oluşturur. Grup içindeki sıralama ve ham kareler değişmez. 20 grup, ortalama uzuv hızına göre sıralanmıştır.

Eski geçiş optimizasyonu çıktısı `data/choreography_reference.csv` dosyasında dondurulur. 404 tohumu, 3500 aday ve eski maliyet fonksiyonu ile yeniden üretilebilirliği doğrulanır. Rastgele yöntem ve geliştirilmiş yöntem bu kaynak gruplarının **tam tekrar sayılarını** korur. Ana deneyde her ajan yalnızca geliştirilmiş dizilimi kullanır.

| Tur | Süre | Hareket sayısı | Grup sayısı | Farklı grup |
|---|---:|---:|---:|---:|
| 1 | 90 sn | 30 | 15 | 3 |
| 2 | 120 sn | 40 | 20 | 6 |
| 3 | 150 sn | 50 | 25 | 10 |
| 4 | 180 sn | 60 | 30 | 15 |

## Kompozisyon yapısı

İlk iki tur giriş–gelişme–zirve–kapanış yapısını kullanır; girişten kapanışa en az bir iki-gruplu motif döner. Üçüncü ve dördüncü tur sahne formunu kullanır. Bu form ekip tarafından tanımlanan bir tasarımdır; belirli bir sahne performansını veya şarkıyı yeniden üretmez.

| Bölüm | Tur 3 | Tur 4 | Amaç |
|---|---:|---:|---|
| Giriş | 18 sn | 24 sn | Düşük/orta bölüm ortalaması ve ortada belirgin bir yoğunluk vurgusu |
| Nakarata hazırlık 1 | 18 sn | 18 sn | Nakaratın altında yoğunluk |
| Nakarat 1 | 24 sn | 30 sn | Tekrarlanabilir dört/beş farklı grup |
| Tempo düşüşü | 12 sn | 12 sn | Nakarattan daha düşük yoğunluk |
| Nakarata hazırlık 2 | 18 sn | 18 sn | İkinci nakarat öncesi hazırlık |
| Nakarat 2 | 24 sn | 30 sn | Birinci nakarat ile birebir aynı grup dizisi |
| Dance break | 24 sn | 30 sn | En yüksek ortalama yoğunluk, farklı gruplar |
| Kapanış | 12 sn | 18 sn | Nakarattan daha düşük yoğunluk |
| Toplam | 150 sn | 180 sn | |

Bir gruptaki iki hareketin ortalama `limb_speed` değeri tur içinde min–max normalize edilir. Bu yoğunluk vekilidir; müzik temposu, fiziksel enerji tüketimi veya sanatsal etki değildir. Hedef yoğunluklar `composition.py` içinde grup konumlarına göre tanımlanır. Girişteki dikkat çekici vurgu, orta konumun başlangıç ve son konumdan daha yüksek yoğunlukta olmasıyla temsil edilir. Sanatsal dikkat çekicilik ölçülmez.

## Arama algoritması

Grup sınırlarında eski geçiş formülü C = gap + 3 × delta_velocity korunmuştur. Yumuşak arama maliyeti 0,45 × normalize ortalama/maksimum sınır maliyeti + 0,50 × hedef yoğunluk MAE + 0,05/(1 + farklı bölümlerde ortak motif sayısı) biçimindedir. İlk iki turda 12 × 2500 aday takasıyla eski kompozisyon araması yapılır. Uzun aynı kaynak kümesi tespit edilirse 32 × 4000 takasla ek 0,10 × aynı kaynak sınır oranı cezası uygulanır. En uzun aynı kaynak zinciri tur 1'de 3, tur 2'de 2 ile sınırlıdır. Tur 1'in sabit grupları, motif ve enerji kuralları altında tam sayımda 3'ün altına inememiştir.

Son iki turda 24 × 4000 takas, 3404 + tur tohumu kullanılır. İki nakaratın eşleşen konumları birlikte değiştirilir: serbest konum takası, iki nakarat konumunun birlikte takası ve nakarat grubu ile serbest konumlardaki aynı grubun iki kopyasının değişimi. Aynı grup çoklu kümesi her adımda korunur. Yumuşak maliyete 0,16 × aynı kaynak sınır oranı eklenir. Geçerlilik koşulları:

- Aynı grup yan yana gelmez; aynı kaynak zinciri en fazla iki gruptur.
- Nakarat 1 ve 2 aynı farklı grupları aynı sırayla içerir. Nakarat, giriş–kapanış motifinin yerini alır; kapanışta giriş motifinin tekrar etmesi zorunlu değildir.
- Girişte, iki hazırlıkta, tempo düşüşünde ve kapanışta ortalama yoğunluk nakarattan en az 0,06 aşağıdadır. Hazırlık ve tempo düşüşü en yüksek yoğunluklu grubu içermez. Nakarattaki en düşük yoğunluk, grup kümesinin alt çeyrek sınırından düşük değildir.
- Dance break grupları birbirinden farklıdır; tümü grup kümesinin medyan yoğunluğuna eşit veya üstündedir. En yüksek yoğunluklu grup dance break içinde yer alır. Dance break ortalaması nakarattan tur 3'te en az 0,06, tur 4'te en az 0,13 yüksektir.
- Birinci ve ikinci tur aynı kaynak dosya düzenlemesinden sonra korunur.

Ağırlıklar, eşikler ve planlar proje tasarım seçimleridir; insan ölçümlerinden kalibre edilmedi. Arama küresel optimumu garanti etmez. Aynı kaynak kimliği hareket benzerliği için bir vekil göstergedir; farklı kaynaklardan gelen gruplar da benzer görülebilir.

## Karşılaştırma

Rastgele yöntem 1404 + tur tohumuyla görsel örnek üretir; 1404–1433 taban tohumlarıyla tur başına 30 rastgele kontrol üretilir. Aşağıdaki rastgele değerler 30 kontrolün ortalamasıdır. Maliyetler tüm üç saniyelik geçişleri kapsar; algoritma değişken olarak grup sınırlarını optimize eder. Yeni sahne formu ile önceki dört bölümlü formun enerji MAE değerleri doğrudan kıyaslanmamalıdır; hedefler farklıdır.

| Tur | Ortalama maliyet: referans / rastgele / geliştirilmiş | Maksimum maliyet: referans / rastgele / geliştirilmiş | Hedef MAE: referans / rastgele / geliştirilmiş |
|---|---|---|---|
| 1 | 0,1826 / 0,1972 / 0,2133 | 0,5393 / 0,5513 / 0,5526 | 0,4962 / 0,4930 / 0,4228 |
| 2 | 0,1577 / 0,2269 / 0,1813 | 0,4781 / 0,5460 / 0,4699 | 0,3537 / 0,3604 / 0,2560 |
| 3 | 0,2448 / 0,2701 / 0,2610 | 0,5803 / 0,7053 / 0,5750 | 0,3403 / 0,3417 / 0,1696 |
| 4 | 0,2496 / 0,2831 / 0,2543 | 0,5910 / 0,6956 / 0,5767 | 0,3517 / 0,3502 / 0,2341 |


Geliştirilmiş yöntemin tüm turlarda kendi hedef yoğunluk profiline sapması hem referanstan hem rastgele kontrol ortalamasından daha düşüktür. Rastgele kontrol ortalamasına göre tur 2–4’te hem ortalama hem maksimum geçiş maliyeti azalır; tur 1’de ikisi de artar. Eski referansa göre ortalama geçiş maliyeti dört turda da artar; maksimum maliyet tur 2–4’te azalırken tur 1’de artar. Bu nedenle yeni yöntem yalnız geçiş maliyetini en aza indiren bir yöntem olarak sunulamaz. Geçiş maliyeti ile kompozisyon kuralları arasında ödünleşim vardır. Tüm hareket ve grup tekrarları korunur, aynı grup bitişik tekrar etmez.

| Bölüm | Tur 3 gerçekleşen yoğunluk | Tur 4 gerçekleşen yoğunluk |
|---|---:|---:|
| Giriş | 0,6281 | 0,3484 |
| Nakarata hazırlık 1 | 0,3847 | 0,2706 |
| Nakarat 1 | 0,7888 | 0,4873 |
| Tempo düşüşü | 0,4872 | 0,1862 |
| Nakarata hazırlık 2 | 0,4222 | 0,2976 |
| Nakarat 2 | 0,7888 | 0,4873 |
| Dance break | 0,9006 | 0,6252 |
| Kapanış | 0,5000 | 0,3664 |

- Tur 3 nakaratı: G06–G11–G10–G08 (aynı sırayla iki kez).
- Tur 4 nakaratı: G10–G18–G12–G16–G17 (aynı sırayla iki kez).


## Görsel önizleme ve kontroller

`python3 -B preview.py` geliştirilmiş dizilimdeki 74 kaynak-dışı kesit için standart 0,5 saniyelik görsel yumuşatma kontrolünü üretir. `python3 -B viewer.py` proje kökünde İngilizce arayüzlü `choreography_viewer_final_en.html` dosyasını üretir. Yöntem, tur, bölüm atlama, kamera yönü, ham, 0,5/0,7 saniyelik yumuşatılmış ve 0,6 saniyelik hareketli geçiş görünümü seçilir. Hareketli geçiş varsayılan önizlemedir. Standart yumuşatma iki sabit poz arasında interpolasyon yapar; hareketli geçiş ise yapay grup sınırının her iki yanında 18 karede mevcut hareket karelerini aynı zaman indeksinde tutarak kademeli konum düzeltmesi uygular. İki uç pozun ortasına ve tahmin edilen ortak hıza doğru yönelir; kolların ve bacakların çerçeveye özgü uzunlukları, düzeltme sırasında yeniden korunur. Sınırlar dışında ve kaynakta kesintisiz geçişlerde kare oluşumu değişmez.

Geliştirilmiş koreografideki 74 kaynak dışı geçiş için 0,6 saniyelik ortak pencerede normal kesit hariç ortalama kare farkı ham görüntüde 0,02212, aynı süreli sabit-poz yumuşatmada 0,01078, hareketli geçişte 0,02250 bulundu. Kesitteki ortalama ani kare farkı hamda 0,37865, hareketli geçişte 0,02122 oldu; 74 kesidin tamamında azaldı. Bu, hareket miktarının sabit-poz yumuşatmaya göre daha iyi korunduğunu gösteren önizleme kontrolleridir. Müzik temposu, gerçek dansçının hareketi veya sanatsal kalite ölçümü değildir. Yumuşatılmış/düzeltilmiş kareler ölçüm veya cevap anahtarı olarak kullanılmaz.

`python3 -B check.py` ve `python3 -B -m unittest -v test_composition test_environment` başarıyla çalıştırıldı (34 test). `python3 -B pilot_environment.py --sensitivity --output results/pilot-final-choreography` ile 528 pilot performans ve duyarlılık kontrolleri tamamlandı. 26 Aralık 2026 incelemesinde bu klasördeki `summary.csv`, `performances.csv` ve `sensitivity.csv` dosyalarının `results/pilot-memory-v2/` altındaki karşılıklarıyla bayt düzeyinde aynı olduğu doğrulandı. Bu eşitlik yalnız kaydedilen pilot ölçütleri içindir; kompozisyonun insan öğrenmesine etkisini göstermez. Ana deney yapılmadı.

## Sınırlamalar

Pelvis-normalizasyonu nedeniyle global sahne konumu yoktur. Müzik vuruşları, dansçının fiziksel hareket güvenliği, görsel uyum ve sanatsal kalite ölçülmedi. Üçüncü ve dördüncü turda tekrarlı nakarat, hareket dizisinin yapısını değiştirir; bu nedenle ana deney sabit koreografilerle yapılmalıdır. Ortak belleğe yoğunluk veya motif bonusu eklenmez. Kaynak verinin kapsamı ve doğrulama sınırları [kaynaklar belgesinde](SOURCES.md) açıklanır.
