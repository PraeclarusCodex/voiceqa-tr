# Türkçe ses deney defteri

## Ne ölçüldü?

12 elle yazılmış cümle, tek yerel macOS Yelda sesi, 60 referans kelime ve iki hazır çok dilli Whisper modeli. Her cümlenin aynı kaydından üç koşul üretildi. Temiz ses, yaklaşık 300–3400 Hz bant ve 8 kHz örnekleme, son olarak aynı banda 10 dB beyaz gürültü. Gerçek telefon kodeği, aksan çeşitliliği, arka plandaki başka bir kişi ve banka trafiği bu deneyde yoktur.

CPU üzerinde Apple Silicon, Python 3.13, NumPy 2.5.5. FP16 ağırlıklar FP32 hesap için açıldı. Aynı Türkçe belirteçleri, 30 saniyeye doldurulan girdi ve tek en olası belirteci seçen çözümleyici kullanıldı. Bu tablo **NumPy referans yolunu** ölçer. CTranslate2 çalışma zamanı ve hızlı motor sonuçları farklı olabilir.

| Model | Koşul | WER ↓ | Hedef ifade ↑ | RTF ↓ | p95 süre |
|---|---|---:|---:|---:|---:|
| base | Temiz | %33,33 | 8/12 | 0,522 | 1,77 sn |
| small | Temiz | %31,67 | 7/12 | 1,416 | 3,94 sn |
| base | Telefon bandı | %51,67 | 3/12 | 0,551 | 1,58 sn |
| small | Telefon bandı | %36,67 | 8/12 | 1,459 | 4,00 sn |
| base | Bant ve gürültü | %95,00 | 0/12 | 0,578 | 2,30 sn |
| small | Bant ve gürültü | %86,67 | 1/12 | 1,445 | 4,18 sn |

[Base satırları](results/reference-base.csv) · [Small satırları](results/reference-small.csv) · [Base özet](results/reference-base.json) · [Small özet](results/reference-small.json)

- **WER** toplam kelime düzenleme hatasını referans kelime sayısına böler. NFC, Türkçe küçük harf ve sözcük sınırları uygulanır. Modelin rakamla yazdığı bir tutar sözle yazılmış referansla aynı sayılmaz. Tutar doğruluğu için ayrıca sayısal anlam eşlemesi gerekir. WER eklemelerle %100'ü aşabilir.
- **Hedef** her cümlede seçilen sözcük dizisinin tam bulunmasıdır. Finansal olmayan iki kontrol de içerir. Klinik bir doğruluk veya dolandırıcılık yakalama oranı değildir.
- **RTF** toplam hesap süresi / toplam ses süresi. Her koşul yaklaşık 26,36 saniye ses içerir. Model yükleme, TTS, kuyruk ve ağ hariçtir. p95 yalnızca 12 örnekten hesaplanır.
- **Karar** telefon bandında small daha az hata yaptı. Base deneyleri daha hızlı çalıştırıyor. Hiçbirini otomatik işlem için kabul etmiyoruz. Bir uzman iki modeli de onaylı ve bağımsız saha verisinde karşılaştırmalıdır.

## Başarısız deneyi de saklıyoruz

Gürültülü bantta spektral bastırma denendi. [Base WER](results/filter-base.json) %95,00'dan %108,33'e, [small WER](results/filter-small.json) %86,67'den %95,00'a yükseldi. Hedef ifadelerde kazanım olmadı. Bu filtre varsayılan akışta kullanılmıyor.

Ham çözümleyiciler beyaz gürültüde metin üretti. Ön kontrol durağan gürültüyü çıkarımdan önce ayırıyor. [Kontrol raporu](results/guard.json) temiz ve telefon bandındaki 24 denemenin geçirildiğini, gürültülü 12 denemenin incelemeye ayrıldığını gösteriyor. Ek 5 ve 20 dB denemelerinde aynı cümleler ve tek ses kullanıldı. Eşik geliştirme örneklerine göre ayarlandı. Gürültülü grupta otomatik kapsama sıfırdır. Reddedilenleri çıkarıp başarı oranı ilan etmiyoruz.

## Tekrar çalıştırma

Proje kökünde sanal ortamı etkinleştirin. Her koşulda aynı işletim sistemi sesini seçin. `local-*` çıktıları Git dışında kalır. Referans sonuçlarının üzerine yazılmaz.

```sh
python -m voiceqa fetch base
python -m voiceqa fetch small
python -m benchmark.audio
python -m benchmark.denoise
python -m benchmark.guard
```

Hızlı çalışma zamanını karşılaştırmak için `python -m pip install -e '.[faster]'` ardından `python -m benchmark.audio --engine faster --models base small` çalıştırın. Farklı TTS kaynaklarıyla yapılan deneyleri aynı tabloya sıralama amacıyla taşımayın.

## İki kanal ve seçici tekrar

Bir sonraki deneyde [yedi kısa senaryo](calls.py) müşteri solda, temsilci sağda olacak şekilde üretildi. İki taraf aynı sentetik sesi kullanır. Bu deney konuşmacı tanıma başarısını ölçmez. İtiraz, önce ve sonra gelen temsilci beyanı, olumsuzluk, olumlu talep, kart kaybı ve futbol konuşması sınanır. Başarı için beklenen inceleme sırası ile hedef olayın birlikte bulunması gerekir. Kapsam dışı senaryoda hiç kanıt olmamalıdır.

| Çalışma biçimi | Beklenen sıra ve olay | Yedi kayıt toplamı | İkinci kez çözülen |
|---|---:|---:|---:|
| [base](results/calls-base.json) | 3/7 | 8,87 sn | 0 |
| [base → gerektiğinde small](results/calls-cascade.json) | 5/7 | 19,28 sn | 3 |
| [small](results/calls-small.json) | 6/7 | 30,67 sn | 0 |

TTS, kayıt birleştirme ve model yükleme süreleri hariçtir. Her yöntemin bir çalıştırması vardır. Seçici tekrar, ilk modelde düşük güven, çözülemeyen konuşma veya belirsiz kapsam oluşunca çalışır. İlk aşamada risk veya açık kapatma ifadesi algılandıysa ikinci model bunu geçersiz kılamaz. İkinci model soru işaretini tek başına kapatamaz. Bu nedenle bir futbol kaydı gereksiz incelemeye gitti. İki modeli bellekte tutmanın RAM maliyeti de vardır.

**Hata analizi.** “İtiraz kaydınızı oluşturdum” ifadesindeki son kişi eki kayboldu. Sistem bunu güçlü bir kapanış beyanı saymadı ve `uncertain_claim` işaretledi. Bu güvenli yönlendirme testte yine hatadır. Kuralı aynı cümlede başarılı görünmek için gevşetmedik. Beyanın itirazdan önce geldiği kontrol, temel metin testlerinde de ayrıca sınanır.

```sh
python -m benchmark.calls --model base
python -m benchmark.calls --model small
python -m benchmark.calls --model cascade
```

## Ubuntu üzerinde farklı bir sesle kontrol

[Elle başlatılan GitHub Actions koşusu](https://github.com/PraeclarusCodex/voiceqa-tr/actions/runs/52793086035) 36 sentetik klibi eSpeak NG Türkçe, Faster-Whisper 1.2.1, CPU int8 ve Silero VAD ile işledi. [Çalışma kaydı](results/linux-faster-base.json) temiz seste 2/12, telefon bandında 1/12, gürültüde 0/12 hedef eşleşmesi verdi. WER sırasıyla %80, %96,67 ve %283,33 oldu. Tekrarlı eklemeler WER'i %100'ün üzerine çıkarabilir. Donanım, sentezleyici ve çözümleyici birlikte değiştiği için fark tek bir bileşene yüklenemez. İşin yeşil tamamlanması yalnız deneyin çalıştığını gösterir.

## Yorum sınırı

Hiçbir çalışma canlı dağıtıma uygunluk kanıtı sunmuyor. Senaryolar geliştirme sırasında gözlendi. Tamamen ayrı, onaylı ve insan etiketli konuşmalar olmadan genelleme veya banka performansı sayılamaz. En önemli sonraki deney aynı gerçek klipler üzerinde motorları ve konuşma koşullarını tek değişkenle karşılaştırmak.
