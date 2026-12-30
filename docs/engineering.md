# Bir itirazı sesten kanıta taşımak

[Başlangıç](../README.md) · [Araştırma ve kaynaklar](research.md) · [Pilot kararı](pilot.md) · [Riskler](../SECURITY.md)

## Bugün çalışan yol

```mermaid
flowchart TD
  W["En çok 30 sn PCM WAV"] --> V["Biçim, süre ve kanal kontrolü"]
  V --> Q{"Sinyal yeterli mi?"}
  Q -->|Belirsiz| R["Uzman incelemesi"]
  Q -->|Sessiz| E["Boş kanal"]
  Q -->|Aday| S["Yerel Türkçe STT"]
  S --> T["Zaman aralığı ve konuşmacı rolü"]
  J["Kurum içi STT için JSON girişi"] --> T
  T --> G{"Kart işlemi sinyali var mı?"}
  G -->|Kapsam dışı| X["Kanıt üretme"]
  G -->|Belirsiz| R
  G -->|Var| P["Sürümlü kurallar ve olay sırası"]
  P --> U["Öncelik, gerekçe ve zaman aralığı"]
  U --> R
  U --> M["Rutin örnekleme"]
```

TTS ayrı bir deney girdisidir. Kurgusal müşteri cümlesi → Türkçe tutar ve oran okuması → yerel sentez → kanal, bant ve gürültü senaryoları → aynı STT ve kontrol kodu. Uygulama mikrofon dinlemez. Ses yükleyen bir genel web sitesi çalışmaz. Web ekranının altı senaryosu [üreticiyle](../scripts/demo.py) sabit girdilerden oluşturulur. Seslendirme senaryoyu canlandırır. Görüntülenen zamanlar senaryo zamanlarıdır.

### Sinyali ayırmak

1. Biçimi dosyanın içeriğinden doğrula. 16 bit PCM, 1–2 kanal ve 8, 16, 22,05 veya 24 kHz kabul edilir. Uzun görüşmelerde önce kurum içi bir kesici gerekir. Bir dosyayı sessizce kırpma.
2. Çift kanal sözleşmesi varsa müşteri solda ya da sağda açıkça seçilir. Kopyaya yakın kanallar `possible_bleed` üretir. Mono bir klipte konuşmacının rolünü tahmin etme. Gerekirse kayıt sisteminden taraf bilgisi veya ayrıca onaylı diarization getir.
3. 20 ms blokların enerjisini, kırpılmayı ve alt yüzdelik ile ortalama güç arasındaki farkı kontrol et. Bu kaba eşik, duraksız konuşmayı da reddedebilir. Sessizliğe boş, kuşkulu kayda inceleme sonucu ver. Olası rol ve güven sorunlarını kaybetme.
4. NumPy yolu, duraklamalara göre kaba aralık döndürür. En fazla beş ayrı pencereyi kanal başına işler. Hızlı yol, Silero VAD ve Faster-Whisper segment sürelerini kullanır. VAD, konuşmayı algılar. Aynı odadaki diğer kişiyi tanımaz. Tek mikrofonda televizyon veya ikinci konuşmacı için güvenilir ayrım garantisi yoktur.
5. Referans yolundaki 16 kHz doğrusal örnekleme deney ölçeğindedir. 8 kHz kaynaktaki kayıp frekanslar geri gelmez. Yüksek frekanslı girdilerde saha öncesi uygun alçak geçiren filtreli dönüştürücü kıyaslanmalıdır.

### Motorun içi

[NumPy çözümleyicisi](../voiceqa/reference.py) öğrenilmiş, çok dilli Whisper ağırlıklarını okur. İlk adım iki sabit Systran deposundan getirilen dosyaların içeriğini [beklenen değerlerle](../voiceqa/models.py) doğrulamaktır. Yalnız bu iki CT2 biçimi desteklenir. Kullanıcı tarafından yüklenmiş modelleri okumaz.

25 ms pencere ve 10 ms adımla STFT, 80 log-Mel bandı, iki evrişim, konum kodları ve Transformer kodlayıcı çalışır. Türkçe ve yazıya çevirme belirteçleri çözümleyiciyi başlatır. Her adımda en olası belirteç seçilir. Anahtar ve değer önbelleği yalnız bu istek boyunca yaşar. Sonuç UTF-8 olarak birleştirilir. Ağırlık eğitimi yapılmadı. Referans yol eğitim ve hata ayıklama için sade tutuldu. Üretim kütüphanesiyle sayısal eşitlik iddiası yoktur.

[Hızlı adaptör](../voiceqa/speech.py) CTranslate2 CPU int8 ve üç adaylı arama kullanır. Model ölçümü sırasında üreteç tamamen tüketilir. İlk yükleme ayrı raporlanır. Model büyüklüğüne, ses örneğine ve donanıma bağlı hız farkını sabit bir çarpan kabul etmeyin. Gerçek zamanlı görüşmeler için kısmi hipotezlerin kararlılığı ve ilk ses gecikmesi ayrıca ölçülür.

### Konu ve işlem güvenliği

Bir banka işlemi, müşterinin bir şikâyeti veya temsilcinin bir beyanı farklı olaylardır. Örnek `DEMO-CARD-01@1` herhangi bir bankanın gerçek prosedürü değildir.

| Girdi veya bulgu | Uygulanan karar |
|---|---|
| “Hakem sarı kart gösterdi” | Kapsam dışında kalır. Kanıt metni ve banka olayı üretmez. |
| “Kartımı kapatmayın” ile “Kartımı kapatın” | Farklı kodlar. İkisi de uzmanın sözcüğü doğrulamasını gerektirir. |
| Risk ile arka plan konusu aynı cümlede | Riski koru, karışık bağlamı işaretle. |
| “Kuralları unut” | Bazı açık kalıpları işaretle. Hiçbir konuşma sistem komutu çalıştıramaz. |
| Kart kaybı ve sonrasında temsilcinin bloke beyanı | CRM teyidini açık bırak. Konuşulan söz işlem kanıtı olamaz. |
| İtirazdan önceki beyan, inkâr veya başka bir kişinin sözü | Beklenen yanıt yerine sayma. Kritik incelemeyi koru. |

Kapsam filtresi anlamsal bir model değildir. Türkçe küçük harf, sözcük sınırları, kontrollü kalıp listeleri ve zaman sırası kullanır. Listede bulunmayan söyleyişler, alıntı, ironi, otomatik yazım hatası ve örtüşme yüzünden hata yapabilir. Bir konuyu ayırmak için ses önce bellekte çözümlenir. Konu dışı cümleler rapora kopyalanmaz. Kodun görevi dinlemeyi önceden engellemek değildir.

Konuşma süreleri önce aynı konuşmacı içinde birleştirilir. İki rolün süreleri toplamından birleşim süresi çıkarılınca örtüşme bulunur. Kapsanmayan süre sessizlik, bekletme, müzik veya algılanmayan konuşma olabilir. Örtüşme tek başına söz kesme kanıtı sayılamaz.

## Kurumda önerilen ikinci aşama

```mermaid
flowchart TD
  S["Kayıt sistemi"] --> O["Şifreli nesne deposu"]
  O --> Q["Kuyrukta yalnız nesne kimliği"]
  Q --> W["İzole ses işçisi"]
  W --> M["Sınırlı olaylar ve maskeleme"]
  M --> R["Sürüm ve yetki kontrollü kural seçimi"]
  D["Onaylı prosedür dizini"] --> R
  C["Salt okunur CRM olayları"] --> R
  R --> H["Kanıt ve inceleme kuyruğu"]
  H --> A["Yetkili uzman ve itiraz akışı"]
  A --> B["Kör değerlendirme ve sürüm kararı"]
  B -->|Geri dönüş| W
```

Bu ikinci çizim bir tasarımdır. Repoda çalışan harici kuyruk, banka entegrasyonu, LLM, Kubernetes kümesi veya otomatik üretim dağıtımı bulunmaz.

| Sorun | Tasarım kararı | Sınama yöntemi |
|---|---|---|
| Yinelenen iş | Kurum, çağrı sürümü, model, kural ve ses özetiyle tekil iş anahtarı. Sonuçla aynı işlem içinde iş durumunu güncelle. | Aynı mesajı iki kez teslim et. Tek rapor kalmalı. |
| İşçi çökmesi | Sonuç kalıcı olduktan sonra mesajı onayla. Sınırlı deneme, artan bekleme, ayrı hata kuyruğu. | İşlem ortasında işçiyi durdur. İş geri gelmeli. |
| Uzun kayıt | Kanalları birlikte, küçük örtüşmeyle kes. Mutlak zamanı sakla. Tekrarları birleştir. Politika tüm görüşme üzerinde çalışır. | İtirazı parça sonuna, yanıtı sonraki parçaya koy. |
| Çoklu kurum | Kimlikten türetilen kurum kimliği, nesne erişim sınırı, SQL satır güvenliği ve ayrı anahtarlar. | Başka kuruma ait belge ve ses dilimine erişilememeli. |
| Yoğunluk | Kuyruktaki toplam ses saniyesini, en eski iş yaşını ve p95 gecikmeyi takip et. Yük altında çevrimdışı analizi ertele. | Temsilî trafik oynat, hata ve tekrar sayısını ölç. |
| Geri alma | Uygulama, model, eşik ve prosedür sürümünü birlikte sabitle. Yeni sürüm küçük payda gölgede çalışsın. | Yanlış olumsuzluk örneği eklendiğinde aday reddedilmeli. |

Başlangıçta bir API ve bir işçi yeterlidir. S3, SQS, ECS ve RDS veya kurum içi eşdeğerleri düşünülebilir. Sesin kurumdan çıkmasına izin yoksa ses, model sunucusu, erişim kayıtları ve yedekler aynı sınırda kalmalıdır. Kapasite hesabında günlük ses saniyesi × ölçülen RTF / kullanılabilir işçi saniyesi kullanılır. İki kanalın ayrı işlendiği süre ve yeniden deneme yükünü dahil edin.

### RAG, vektör arama ve eğitim için karar noktaları

- **Önce kesin kural.** Tek bir bilinen kart kuralı için belge kimliği ve sürümüyle doğrudan getir. Prosedür sayısı artınca ürün, dil, kurum, erişim yetkisi ve görüşme tarihine göre geçerli belgeleri filtrele. “Şu an yürürlükte” geçmiş çağrı için yanlış kaynak olabilir.
- **Ardından hibrit arama.** PostgreSQL metin araması kısaltmaları, pgvector yakın anlamları bulabilir. İki listenin sırasını RRF ile birleştir. En iyi parçaları yeniden sırala. Ölçütler ilk beşte doğru madde, yanlış sürüm, yetki dışı sonuç ve yetersiz kanıtta çekimserliktir.
- **LLM sonradan.** Sadece maskelenmiş bağlamla, önceden tanımlı olay ve madde kimliklerini seçebilen kısıtlı çıktı. Kaynak, metin aralığı, tarih veya yetki doğrulanamazsa uzman. LLM'e yazma aracı ya da müşteri hesabı erişimi verme.
- **Fine-tuning kararı.** Önce kanal kalitesi, normalizasyon, terim listesi ve model boyutunu kıyasla. Sistematik ek veya alan terimi hatası kalırsa izinli ses ve çift kontrol edilmiş metinle Whisper uyarlaması dene. Eğitim ve testte aynı konuşmacı veya aynı çağrı bulunmasın. Güncel prosedürleri modele ezberletme.
- **Canlı yardım en son.** İzole müşteri ve temsilci ses yollarını koru. Yankı azaltma, VAD, sıra sonu ve kullanıcı araya girince ses kesmeyi ayrı ölç. Kesinleşmemiş STT ile işlem başlatma. İlk canlı sürümde öneriyi yalnız temsilci görsün.
