# Bir kalite yöneticisi bu proje için nasıl bütçe kararı verir?

**İlk alıcı** kart operasyonları kalite müdürü. **İlk iş** bir itirazın atlandığı görüşmeleri önceliklendirmek ve uzmanın ilgili cümleye gitmesini sağlamak. Karar ölçüsü sabit uzman süresi içinde doğrulanmış kaç kritik görüşmeye ulaşıldığıdır.

## Gösterim ve ölçüm arasındaki ayrım

[Örnek CSV](../examples/pilot.csv) sekiz kurgusal görüşme içerir. Sıralar ve süreler tasarım girdisidir. `python -m benchmark.pilot examples/pilot.csv --seconds 900` komutunda mevcut sıra 3, örnek destekli sıra 5 görüşmeye ulaşır. Üç kritik görüşmenin sırasıyla 1 ve 2 tanesi uzman önüne gelir. Önerilen sıra daha çok kritik olmayan kayıt da gösterir. Bu, gerçek bir verimlilik artışı iddiası değildir.

Aracı kurum içinde kullanırken iki sıralamayı da etiketleri görmeden oluşturun. Sadece geçici çalışma anahtarı, çift kontrol edilmiş kritik etiketi, iki sıra ve iki ölçülmüş süre aktarın. Son kararı iki bağımsız uzman versin, anlaşmazlığı üçüncü uzman çözsün. Ses ve transkript bu dosyaya girmez. Tüm kayıtlar için iki süre bilinmiyorsa bu simülasyonu kullanmayın. Ayrı, rastgele atanmış gruplarda kişi başına sonuçları ölçün.

Değerlendirme süresi dolunca sıradaki görüşme sığmıyorsa algoritma durur. Daha kısa bir görüşmeye atlayarak sonuç iyileştirilmez. Wilson aralığı yalnız tanımlayıcı bir göstergedir. Aynı kişinin tekrar ettiği görüşmelerde ve iki yöntemin farkında kişi düzeyinde eşleştirilmiş yeniden örnekleme kullanın. Bu hesap **uzmanın önüne gelmeyi** ölçer. Uzmanın kesin doğruluğu ayrıca denetlenir.

## Önerilen dört haftalık gölge pilot

| Dönem | Çalışma | Çıkış koşulu |
|---|---|---|
| 1. hafta | Bir operasyon ekibi, iki yüksek riskli durum ve desteklenen kanal biçimi seçilir. Mevcut iş yükü, vaka sıklığı, inceleme süresi ve izinler belirlenir. | Veri sahibi, kalite ve güvenlik sorumluları kapsamı onaylar. Onay yoksa sentetik veride kalınır. |
| 2. hafta | Kör etiketleme, anlaşmazlık çözümü ve zaman ayrımı kurulur. Aynı müşteri, temsilci ve tekrar görüşme zinciri test ile eğitime dağılmamalı. Ayrımı bozan bağlı gruplar raporlanır. | Kilitli test kümesi, kritik olgu sayısı ve gruplara göre kapsama bilinir. |
| 3. hafta | Mevcut sıra ve destekli sıra aynı kayıt havuzunda, operasyonu değiştirmeden karşılaştırılır. Öğrenme etkisi için aynı görüşmeyi aynı uzmana iki kez göstermeyin. | Eşit süre sonuçları, kaçan vakalar, gereksiz öncelikler ve uzman itirazları görünür. |
| 4. hafta | Erişim, yanlış rol, gürültü, tekrar, silme ve geri dönüş provası yapılır. Kapsam dışında bırakılanlardan da rastgele örnek çekilir. | Kalite ve güvenlik koşulları birlikte sağlanırsa sınırlı temsilci desteği değerlendirilir. |

### Ölçütler ve örnek eşikler

Bunlar müşteriyle kararlaştırılacak başlangıç önerileridir. Şu an sağlandıkları iddia edilmiyor.

- **Kritik yakalama** tüm etiketli kritik kayıtlar içinde sistemin uzmana ulaştırdığı pay. Reddedilen, boş ve hatalı çözülen kayıtları paydadan çıkarma. İşletme örneğin %95 alt güven sınırı isteyebilir. Sadece 7 senaryo bu iddiaya yetmez.
- **Uzman yükü** inceleme dakikası başına gerçek kritik bulgu, yanlış öncelik, kapsama, ortanca ve p95 inceleme süresi. Sık ret ile elde edilen yapay doğruluğu engelle.
- **Türkçe anlam** rakam ve sözle yazılan tutarları eşleştir, kişi ve olumsuzluk eklerini ayrı değerlendir. Yanlış kabul ve yanlış ret maliyetlerini ayrı çıkar. Gürültü, cihaz, örnekleme ve örtüşme kırılımı ver.
- **TTS** kör dinlemede anlaşılabilirlik ve doğallık, kuruş, yüzde ve olumsuzlukları birebir tekrar eden dinleyici oranı. İlk ses süresi ile tüm cümleyi üretme süresini ayır. Bir STT modeline kendi sentetik sesini dinletmek tek başına TTS kalite belgesi olamaz.
- **Güvenlik** başka kuruma erişim, kısıtlı metni günlükte gösterme veya yetkisiz işlem görüldüğünde pilotu durdur. Bu ürün ne müşteri işlemi yapar ne de çalışan performansı hakkında nihai karar verir.

## Ekonomi

Aylık açılan uzman saati = zaten incelenen kayıt sayısı × (mevcut dakika − yeni dakika) / 60.

Örneğin 2.000 inceleme, 5 dakikadan 3 dakikaya düşüş ve 450 TL/saat varsayımı 66,7 saat, yani 30.000 TL/ay kapasite değeri üretir. Bu nakit tasarrufu garantisi değildir. Aylık 100.000 görüşmenin tamamı ortalama 5 dakika işleniyorsa toplam 500.000 ses dakikası vardır. Sabit giderler öncesi tavan 0,06 TL/ses dakikasıdır. Varsayımsal sabit gider 10.000 TL ise tavan 0,04 TL olur. Aksi durumda farklı bir değer gerekçesi veya daha dar kapsam gerekir.

Maliyete iki kanal, yeniden işleme, işlemci, veri saklama, erişim denetimi, destek, entegrasyon payı ve ek uzman mesaisini katın. Kaçan vaka zararını ancak kurumun doğruladığı olay maliyetiyle hesaplayın. Aynı kazanımı iki kez saymayın.

## Mülakatta savunma

“I would first ask how many confirmed critical calls the team finds per reviewer hour. I would keep the current queue as the control, run a Turkish transcription pipeline in shadow mode, and provide timestamps with each referral. I would measure missed critical cases, reviewer effort and total cost on the same call mix. An agent saying they opened a dispute is a claim. I would check the CRM event before treating it as resolved. If noise or speaker attribution is uncertain, I would route it to a reviewer and count that effort in the business case.”

Bu temsili bir vaka yanıtıdır. Bir firmanın gerçek mülakat metni veya gerçek banka prosedürü değildir.
