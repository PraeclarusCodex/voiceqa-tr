# VoiceQA TR

**Local Turkish speech recognition and call review for card disputes.** Inspect the evidence behind a referral, reproduce the measurements and test what breaks under telephone noise. Experimental, synthetic data only.

**Bir çağrı uzmanının önce hangi kaydı dinlemesi gerekir?** VoiceQA TR, kart kaybı ve harcama itirazı sinyallerini bulur. Müşterinin itirazını, temsilcinin ardından ne söylediğini ve kontrol edilmesi gereken zaman aralığını gösterir. CRM teyidi olmadan işlem tamamlandı sayılmaz. Banka işlemi ve çalışan puanlaması yoktur.

## İlk deneme · Python 3.11+

Ses modeli, API anahtarı ve ek paket olmadan projenin kökünde çalıştırın.

```sh
python3 -m voiceqa qa examples/dispute.json
```

Kurgusal görüşmede müşteri 3,1. saniyede bir işleme itiraz eder. Temsilci 10,8. saniyede beklemesini söyler. Sonuç `priority` olur. Raporda olay kodu ve zaman aralığı bulunur. Ham metin yer almaz.

## Yerel ses deneyi

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[fetch,api,test]'
python -m voiceqa fetch base
echo 'Kartımda tanımadığım bir işlem var.' | python -m voiceqa tts demo.wav
python -m voiceqa analyse demo.wav
python -m voiceqa stt demo.wav --show-text
python -m pytest -m 'not speech'
```

macOS için Yelda, Linux için sistemde kurulu espeak-ng gerekir. İndirme komutu ağırlıkları bir kez alır. Çıkarım yerel dosyaları okur. Son STT komutu ham metni bilerek terminale basar. Yalnız sentetik ses kullanın.

Model karşılaştırması için [deney notlarına](benchmark/README.md) bakın. İlk uygulama kısa kliplerle sınırlıdır. Özel kayıtlar ve model dosyaları repoya girmez.

## Lisans

Özgün kod [MIT](LICENSE) lisanslıdır. Sesler, veri kümeleri ve ağırlıklar kendi şartlarına tabidir.
