# Kurulum ve kullanım

[Başlangıç](../README.md) · [Güvenlik sınırı](../SECURITY.md) · [Ölçüm yöntemi](../benchmark/README.md)

## Model olmadan

Python 3.11 veya üstünde, depo kökünden çalıştırın. Bu bölüm ek paket istemez.

```sh
python3 -m voiceqa qa examples/dispute.json
python3 -m benchmark.pilot examples/pilot.csv --seconds 900
echo 'Hesabınızda 12.450,75 TL var.' | python3 -m voiceqa normalize
```

Web demosunu kullanmak için depoyu indirin ve `web/index.html` dosyasını üç komşu dosyasıyla birlikte açın. Sunucu, oturum, mikrofon veya müşteri kaydı gerekmez. Veri ve hesaplar `python3 -m scripts.demo` ile yeniden üretilir. Tarayıcı yalnız cihazda yerel Türkçe ses varsa işaretli replikleri seslendirir. Ses yoksa metin ve zaman çizgisi kullanılabilir. Kurgu örnekleri ve süreleri gerçek konuşma kaydı değildir.

## Ses motorları

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[api,fetch,test]'
python -m voiceqa fetch base
python -m voiceqa fetch small
echo 'Kartımda tanımadığım bir işlem var.' | python -m voiceqa tts demo.wav
python -m voiceqa stt demo.wav --model small --show-text
python -m voiceqa analyse demo.wav --model small
python -m voiceqa analyse demo.wav --model cascade
```

- İndirme sırasında ağ gerekir. Çıkarım yalnız önceden indirilen sabit sürümleri kullanır. Önbellek için `HF_HUB_CACHE` veya `HF_HOME` tanımlanabilir.
- Varsayılan CLI motoru NumPy referans yoludur. Daha hızlı adaptör için `python -m pip install -e '.[faster]'` kurun ve `--engine faster` ekleyin. Seçici tekrar `analyse` komutunda iki modeli belleğe yükler. API tek model kullanır.
- Mono kayıt bilinmeyen rol alır. Kayıt sağlayıcısı doğruladıysa çift kanala `--layout customer-left` veya `--layout agent-left` ekleyin. Örnek 8/16/22,05/24 kHz, 16 bit PCM WAV, 0,2–30 saniye kabul edilir.
- Varsayılan TTS macOS'ta Yelda, Linux'ta kurulu `espeak-ng` komutunu kullanır. CLI çıkış dosyasının üzerine yazmaz. Sayı biçimleri Türkçe TL ve yüzde ile sınırlıdır. Desteklenmeyen rakamlar ve ham fonem komutları reddedilir. Kişisel deney için `python -m scripts.demo --audio` dosyayı `private/` altına üretir. Sistem sesini dağıtmayın. Ticari gösterim için lisanslı bir ses edinin.
- İsteğe bağlı Piper adaptörü, `python -m piper_tts` komutunu sağlayan kurulum, doğrulanmış bir yerel `.onnx` dosyası ve yanındaki `.onnx.json` dosyasını bekler. `tts` komutuna `--voice /tam/yol/ses.onnx` eklenebilir. Bu adaptör burada ses modeliyle doğrulanmadı.

## Yerel HTTP

Aşağıdaki örnekte sunucu ve istemci aynı terminal ortamını kullanır. Erişim anahtarı her başlatmada değişir. Gerçek kayıt kullanmayın.

```sh
export VOICEQA_TOKEN="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export VOICEQA_ENGINE=reference VOICEQA_MODEL=small
python -m uvicorn voiceqa.api:create_app --factory --host 127.0.0.1 --port 8117 --workers 1 --no-access-log --no-proxy-headers --limit-concurrency 12 &
server_pid=$!
```

Sunucu hazır olunca örnek isteği gönderin. Python istemcisi anahtarı komut satırı argümanı olarak taşımaz.

```sh
python - <<'PY'
import os
from pathlib import Path
import httpx
headers = {"Authorization": "Bearer " + os.environ["VOICEQA_TOKEN"]}
with httpx.Client(base_url="http://127.0.0.1:8117", headers=headers, trust_env=False) as client:
    print(client.get("/health").json())
    response = client.post("/v1/qa", content=Path("examples/dispute.json").read_bytes(),
                           headers={"Content-Type": "application/json"})
    response.raise_for_status()
    print(response.json()["route"])
PY
kill "$server_pid"
unset VOICEQA_TOKEN
```

| Uç | Kabul ve yanıt |
|---|---|
| GET /health | Uygulama canlılığı ve modelin belleğe alınmış olma durumu. Sağlıklı yanıt model dosyasının varlığını kanıtlamaz. |
| POST /v1/qa | JSON, en çok 128 KiB. Süre, konuşmacı, tam sayı milisaniye ve metin. Örnek sözleşme [burada](../examples/dispute.json). |
| POST /v1/audio | Ham audio/wav gövdesi. İsteğe bağlı X-Channel-Layout başlığı. Çıktı olay ve zamanlarla sınırlı. |
| POST /v1/simulate/{preset} | dispute, hold veya amount için sesli WAV. Dışarıdan serbest metin almaz. |

Hatalar 401 yetki, 413 boyut, 415 biçim, 422 içerik, 429 meşgul, 503 motor veya servis sorunu olarak döner. İstek zaman aşımı ve hız kotası kurum ağ geçidinin işidir.

## Docker

```sh
sh scripts/container-smoke.sh
```

Betik imajı üretir ve ağsız, salt okunur, yetkisiz kullanıcıyla bir geçici konteynerde sağlık, kimlik kontrolü, JSON inceleme ve yerel TTS testi çalıştırır. Host portu açmaz. Model ağırlıkları imajda yoktur. Gerçek ses analizi için doğrulanmış Hugging Face önbelleğini salt okunur olarak `/models/hub` konumuna bağlayın. Servis olarak kullanıldığında yalnızca loopback'e port yayınlayın. Mevcut imaj NumPy yolunu içerir.

## Geliştirme ve sürekli kontrol

```sh
ruff check .
python -m pytest -q -m 'not speech'
python -m scripts.demo --check
VOICEQA_SPEECH=1 python -m pytest -q -m speech
```

Son komut, yerel Yelda ve base ile kaydedilmiş örnek davranışı sınar. Farklı bir TTS sesi aynı transkripti vermeyebilir. CI normal gönderimlerde model indirmez. Ana dala gönderimde izole konteyner testi yapılır. Linux ses karşılaştırması için Actions içindeki VoiceQA checks ekranından isteğe bağlı deneyi başlatın. Raporları deney günlüklerinden karşılaştırın. Üretim dağıtımı bu iş akışının kapsamı dışındadır.
