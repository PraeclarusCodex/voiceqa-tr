# VoiceQA TR

[![VoiceQA checks](https://github.com/PraeclarusCodex/voiceqa-tr/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/PraeclarusCodex/voiceqa-tr/actions/workflows/ci.yml)
[English overview](README.en.md) · [Kurulum](docs/running.md) · [Mimari](docs/engineering.md) · [Ölçümler](benchmark/README.md) · [Pilot](docs/pilot.md) · [Araştırma](docs/research.md)

**Bir kalite uzmanı, bir saat içinde kaç kritik çağrıya ulaşabilir?** VoiceQA TR, kart itirazı ve kayıp bildirimlerini zamanlarıyla işaretler. Uzman, müşterinin talebini ve ardından verilen yanıtı inceleyebilir. Bir temsilcinin “işlemi yaptım” demesi, bankanın işlem kaydının doğrulandığı anlamına gelmez.

![18 saniyelik kurgusal bir kart itirazında müşterinin talebi, verilen yanıt ve olumsuz ifade](docs/example.svg)

> **Deneysel sürüm.** Yalnızca sentetik veriyle değerlendirildi. Ses yolu 0,2–30 saniyelik klipleri kabul eder. Kurallar Türkçe kart görüşmeleriyle sınırlı. Müşteri işlemi yapmaz, personele puan vermez. [Güvenlik sınırını okuyun.](SECURITY.md)

## İki dakikada dene

Python 3.11+ yeterli. Aşağıdaki iki Python komutu ek paket ve model istemez.

```sh
git clone https://github.com/PraeclarusCodex/voiceqa-tr.git
cd voiceqa-tr
python3 -m voiceqa qa examples/dispute.json
python3 -m benchmark.pilot examples/pilot.csv --seconds 900
```

**Görsel demo** için indirilen klasörde [web/index.html](web/index.html) dosyasını tarayıcıda açın. Altı kurgusal görüşme arasında geçiş yapın. “Ses testleri” ekranında gürültünün etkisini görün. “Pilot hesabı” ekranında süre bütçesini değiştirin. Tüm veriler yereldir. Seslendirme için cihazda yerel Türkçe ses gerekir.

**İlk vaka.** [Örnek görüşmede](examples/dispute.json) müşteri 3,1 saniyede işleme itiraz eder. Temsilci 10,8 saniyede beklemesini söyler. Müşterinin “kapatmayın” talebi ayrı işaretlenir. Sonuç `priority` olur. İnceleme yanıtı ham metin yerine olay kodlarını ve zamanlarını içerir.

## Türkçe ses üret ve incele

macOS'ta Yelda veya Linux'ta kurulu espeak-ng ile kişisel bir deneme yapabilirsiniz. Model bir kez indirilir. Sonraki çıkarımlar cihazda çalışır.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[fetch,api,test]'
python -m voiceqa fetch small
echo 'Kartımda tanımadığım bir işlem var.' | python -m voiceqa tts demo.wav
python -m voiceqa analyse demo.wav --model small
python -m voiceqa stt demo.wav --model small --show-text
```

Son komut metni terminale basar. Özel kayıt kullanmayın. [Çift kanal, Faster-Whisper, yerel HTTP ve Docker](docs/running.md) · [Test ve katkı rehberi](CONTRIBUTING.md)

## Hızın bedeli

Aynı yedi kısa, çift kanallı Türkçe senaryoda beklenen yönlendirme ve hedef olay birlikte arandı. Yerel Apple Silicon CPU, tek sentetik ses, NumPy referans motoru. Ağırlık yükleme ve sentez hariçtir.

| Deney | Doğru sıra + olay | Toplam süre |
|---|---:|---:|
| [Whisper base](benchmark/results/calls-base.json) | 3/7 | 8,87 sn |
| [Belirsizlikte ikinci model](benchmark/results/calls-cascade.json) | 5/7 | 19,28 sn |
| [Whisper small](benchmark/results/calls-small.json) | 6/7 | 30,67 sn |

**Neyi kaçırdı?** “Oluşturdum” kelimesindeki son kişi eki kaybolunca sistem beyanı doğrulayamadı. Adayı incelemede tuttu. Ayrı bir testte telefon bandında gürültü eklenince small modelinin hedef eşleşmesi 8/12'den 1/12'ye indi. Denediğimiz gürültü filtresi hatayı artırdığı için devreye alınmadı. [Sonuçlar, başarısız deneyler ve yeniden çalıştırma](benchmark/README.md)

## Kodda nereden başlamalı?

| Mühendislik sorusu | Uygulama |
|---|---|
| Hazır ağırlıkla Türkçe STT nasıl çalışır? | [NumPy ile log-Mel, dikkat ve belirteç çözümü](voiceqa/reference.py) · [Faster-Whisper adaptörü](voiceqa/speech.py) |
| “12.450,75 TL” nasıl okunur? | [Türkçe tutar ve yüzde kuralları](voiceqa/turkish.py) |
| Gürültü, kanal karışması ve belirsiz sonuç ne olur? | [Akustik kontrol ve seçici tekrar](voiceqa/pipeline.py) |
| “Kapatın” ve “kapatmayın” nasıl ayrılır? | [Olay sırası ve alan kuralları](voiceqa/qa.py) · [Testler](tests/test_rules.py) |
| İnceleme zamanı ve yanlış alarm yükü nasıl ölçülür? | [Aynı bütçede iki kuyruk](benchmark/pilot.py) · [Kör pilot tasarımı](docs/pilot.md) |
| Nasıl çalıştırılır ve doğrulanır? | [FastAPI](voiceqa/api.py) · [Docker](Dockerfile) · [GitHub Actions](.github/workflows/ci.yml) |

## Sınırlar ve bir sonraki deney

Sistem henüz canlı çağrı dinlemez. Aynı mikrofonun aldığı ikinci bir kişiyi kusursuz ayıramaz. Desteklenen konular için kurallardan yararlanır. RAG, pgvector, kurum CRM bağlantısı, gerçek zamanlı yardım ve fine-tuning [tasarım aşamasındadır](docs/engineering.md). Sıradaki karar, izinli ve bağımsız telefon kayıtlarında **uzman saati başına doğrulanmış kritik bulgu** ve yanlış alarm yüküyle verilmelidir.

## Lisans

Özgün proje kodu [MIT](LICENSE) lisanslıdır. Model ağırlıkları ve ses kayıtları dağıtılmaz. Sentezleyici, ses ve eğitim verisinin kullanım şartlarını ayrı kontrol edin. Apple sistem sesiyle üretilen denemeleri kişisel kullanımda tutun. Firma gösterimleri için kullanım hakkı açık bir ses sağlayın. [Kaynaklar ve lisans notları](docs/research.md)
