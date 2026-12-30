# Türkçe konuşma teknolojileri için kaynaklar ve seçimler

[Başlangıç](../README.md) · [Mimari](engineering.md) · [Deneyler](../benchmark/README.md)

Karar ölçütü Türkçe telefon konuşmasında bir itirazı kaçırma, ilgisiz sesi bankacılık sinyali sayma, inceleme zamanı, çalıştırma maliyeti ve kullanım hakkıdır. Projelerin yayımladığı hız veya doğruluk sayıları farklı donanım, dil ve veri nedeniyle doğrudan karşılaştırılamaz. Aşağıda **denendi** ifadesi yerel veya kayıtlı CI çalışması olan bileşenleri gösterir. Diğerleri kaynak incelemesidir.

## Türkiye ve Türkçe

| Birincil kaynak | Ne işe yarıyor? | Bu proje için karar |
|---|---|---|
| [SESTEK ve QNB Türkiye vaka yazısı](https://www.sestek.com/success-stories/qnb) | Tahsilat operasyonunda sessizlik takibi ve kalite yönetimi. Sağlayıcının müşteri anlatımında ayda 704 saat kazanım bildiriliyor. | Satın alma gerekçesi için inceleme süresini ölç. Bu ticari vaka bağımsız kıyas veya bizim için tasarruf tahmini sayılamaz. |
| [TurkASR-Bench ve KDHO](https://huggingface.co/datasets/yagmurtuncer/turkasr-bench) | Yedi farklı kaynaktan Türkçe ses ve ek duyarlı ölçüm yaklaşımı. | Genel Türkçe kontrolü için aday. Kaynak lisansları ve erişim koşulları farklı. Kurum verisinden ayrı tut. |
| [TurkMedSTT](https://github.com/muhammedkumcu/turkmedstt) | Alan terimlerini, genel Türkçeyi ve model uyarlamasını ayrı sınayan bir çalışma. | Tıbbi sonucu bankacılığa aktarma. Alan terimi testini genel testten ayırma fikrini kullan. |
| [Zemberek NLP](https://github.com/ahmetaa/zemberek-nlp) | Türkçe biçimbilim ve sözcük çözümleme. | “Oluşturdum / oluşturdu” gibi kişi eki hatalarını deneylerde etiketlemek için aday. Bir dil aracına dayanıp finansal ifadeyi sessizce değiştirme. |
| [YTÜ COSMOS Türkçe BERT](https://huggingface.co/ytu-ce-cosmos/turkish-base-bert-uncased) | Türkçe metin sınıflandırması için uyarlanabilecek temel dil modeli. | Kart ve kart dışı örnekler çoğaldığında küçük bir niyet sınıflandırıcısını mevcut kurallarla kör veride karşılaştır. |

## Konuşma tanıma, ayrıştırma ve sentez

| Kod / model | İncelenen tasarım | Karar |
|---|---|---|
| [Whisper](https://github.com/openai/whisper) · [ses](https://github.com/openai/whisper/blob/main/whisper/audio.py) · [model](https://github.com/openai/whisper/blob/main/whisper/model.py) | Çok dilli kodlayıcı, çözümleyici, log-Mel ve belirteçler. | Hazır ağırlıklarla çalışan bağımsız NumPy çıkarım yolunu denedik. |
| [CTranslate2](https://github.com/OpenNMT/CTranslate2/blob/master/python/ctranslate2/specs/model_spec.py) · [base](https://huggingface.co/Systran/faster-whisper-base/tree/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66) · [small](https://huggingface.co/Systran/faster-whisper-small/tree/536b0662742c02347bc0e980a01041f333bce120) | Ağırlık biçimi ve sabit depolar. | İki dosya kümesi doğrulandı. Model ağırlıkları repoya konmadı. |
| [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) · [Silero VAD](https://github.com/snakers4/silero-vad) | CPU int8, sözcük zamanı ve konuşma algılama. | Linux üzerinde espeak-ng ile denendi. Bu ses kaynağında hatalar yüksek. |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | Apple Silicon, Metal, Core ML ve CPU yolları. | Aynı test setinde enerji, tepe bellek ve gerçek zaman katsayısı için sıradaki yerel aday. |
| [pyannote.audio](https://github.com/pyannote/pyannote-audio) · [Community-1](https://huggingface.co/pyannote/speaker-diarization-community-1) | Konuşmacı zaman kümeleri. | Önce çift kanal. Mono için erişim koşulları incelendikten sonra aday. Konuşmacı etiketini müşteri rolü sanma. |
| [Piper CLI](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md) · [motor lisansı](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md) · [Türkçe ses kartı](https://huggingface.co/rhasspy/piper-voices/blob/main/tr/tr_TR/dfki/medium/MODEL_CARD) | Yerel ONNX sentezi ve fonemleme. | CLI adaptörü mevcut, çalıştırılmadı. Motor GPL koşullarıyla, Türkçe DFKI kartındaki kaynak veri CC BY-NC-SA koşullarıyla ayrı incelenmeli. Model hakları için otomatik sonuç çıkarılamaz. |
| [Chatterbox Multilingual](https://github.com/resemble-ai/chatterbox) | Türkçe desteği olan sinirsel sentez adayı. | Ses hakları açık bir kaynakla, aynı metinlerde kör dinleme ve ilk ses süresi testi. Ses klonlama kapsam dışında. |
| [ESPnet](https://github.com/espnet/espnet) · [Whisper uyarlama rehberi](https://huggingface.co/blog/fine-tune-whisper) | ASR ve sentez eğitim akışları. | Hata günlüğü belirli bir örüntü gösterirse ve kullanım izni olan veri varsa uyarlamayı araştır. |
| [Apple macOS Sequoia lisansı](https://www.apple.com/legal/sla/docs/macOSSequoia.pdf) · [eSpeak NG](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md) | Kişisel yerel ses deneyi ve taşınabilir Linux kontrolü. | İkisi de denendi. Apple sistem sesiyle üretilmiş kayıtları yayımlamayın veya ticari sunumda kullanmayın. Firma demosu için ayrıca yetkilendirilmiş bir ses sağlayın. |

## Sistemin etrafı

| Kaynak | Tasarım çıkarımı |
|---|---|
| [AWS Post Call Analytics örneği](https://github.com/aws-samples/amazon-transcribe-post-call-analytics) | Kayıt sonrası işleme, kullanıcı arayüzü ve sağlayıcı parçalarını ayrı değerlendirin. |
| [Amazon Transcribe dil tablosu](https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html) | Türkçe satırında toplu ve koşullu akış desteği yer alıyor. Özel dil modeli, otomatik redaksiyon ve Call Analytics için destek işaretlenmemiş. Hedef bölgede tekrar doğrulayın. |
| [pgvector](https://github.com/pgvector/pgvector) | Vektör ve metin aramasını aynı erişim sınırında birleştirme. Küçük kural kümesinde kesin seçimi önde tutun. |
| [LiveKit Agents](https://github.com/livekit/agents) · [kesinti yönetimi](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/) · [Pipecat](https://github.com/pipecat-ai/pipecat) | Gerçek zamanlı oturum, kullanıcı araya girdiğinde sesi kesme ve sıra yönetimi. Saha pilotundan sonra incelenecek. |
| [OWASP LLM01](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · [GitHub güvenli kullanım](https://docs.github.com/en/actions/reference/security/secure-use) | Veri ve komut sınırları, en az yetki, geçici çalıştırıcılar ve sabit action sürümleri. |
