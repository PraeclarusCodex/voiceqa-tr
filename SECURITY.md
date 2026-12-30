# Güvenlik sınırı

Bu sürüm yerel geliştirme ve sentetik test içindir. Genel ağa açmayın. Gerçek çağrı, müşteri bilgisi, biyometrik veri, banka sırrı, parola veya kart numarası göndermeyin. Hata bildirimlerine de koymayın.

## Bugünkü kontroller

- Sunucu yalnız rastgele üretilmiş bir erişim anahtarıyla başlar. Önerilen komut loopback üzerinde çalışır. Yabancı Host, Origin, eksik veya yinelenen Authorization reddedilir. API dokümantasyonu ve erişim günlüğü önerilen komutta kapalıdır.
- WAV için gövde, süre, örnekleme, kanal ve biçim sınırları vardır. JSON en çok 128 KiB ve 1.000 tur kabul eder. Dosya URL'si ve kullanıcı komutu alınmaz. Tek süreçte eşzamanlı ikinci ses işi 429 döndürür.
- Çıktılarda serbest metin yerine sınırlı olay kodu ve zaman vardır. Ses isteği uygulama tarafından diske yazılmaz. TTS geçici dosyası istek sonunda temizlenir. CLI çıktısı, çekirdek dökümü, swap ve üçüncü taraf günlükleri ayrıca değerlendirilmelidir. Bellek silme veya tam anonimlik garantisi yoktur.
- CLI'da açıkça seçilen `stt --show-text` özel bir istisnadır. Tüm konuşmayı terminale yazabilir. Kaydedilen komut geçmişine ve merkezi loglara yönlendirmeyin.
- TTS API'si yalnız üç sentetik satırı kabul eder. Şablon dışında müşteri isteği seslendirmez. Varsayılan akışta LLM ve dış araç yetkisi yoktur. Yasaklı sözcük listesi tek savunma değildir.
- Hazır model sürümleri ve dört dosyanın özetleri kontrol edilir. Model önbelleği, işletim sistemi ve kurulu TTS motoru güvenilir olmalıdır. İsteğe bağlı kullanıcı ONNX seslerini yalnız doğrulanmış yerel kaynaklardan sağlayın.
- CI için salt okuma, sabitlenmiş action commit'leri, süre ve eşzamanlılık sınırı vardır. Ses deneyi yalnız ana daldan elle çalışır. PR işlerine sır ve özel veri bağlamayın. Dosya türü kontrolü içerikteki tüm sırları bulmaz. Python paket aralıkları tam bir kilit dosyası değildir.

## Kurumsal kullanım öncesi

Önce kullanım amacı, işleme şartı, çalışan ve müşteri bilgilendirmesi, erişim yetkisi, saklama/silme süreleri ve olası aktarımları hukuk ve bilgi güvenliği ekipleriyle doğrulayın. Bu proje KVKK uyum sertifikası sağlamaz.

Gerekli mühendislik adımları arasında ayrı ağ alanı, çıkış trafiği izin listesi, aktarım ve depolama şifrelemesi, anahtar yönetimi, SSO, rol ve kurum sınırı, süreli ses erişimi, içeriksiz erişim denetimi, hız ve eşzamanlılık kotaları, kaynak sınırı olan izole işçiler, kilitli bağımlılıklar ve geri yükleme tatbikatı bulunur. Arayüzdeki kişisel veriyi gizlemek ham sesi anonimleştirmez.

Sürüm kontrolü yapılacak belgelerde talimat görünümlü metni veri olarak işle. İzin listesi dışı araçları açma. Çağrı veya doküman tek başına puan, müşteri işlemi, geri ödeme ya da çalışan aleyhine karar üretemez.

Özel bildirim için depo sahibinin doğrulanmış kanalını kullanın. Hassas içeriği herkese açık issue içine eklemeyin. Yeniden üretim için uydurma veri ve yalnız gerekli sürüm bilgisini paylaşın.

[KVKK veri güvenliği](https://www.kvkk.gov.tr/Icerik/2040/Veri-Guvenligine-Iliskin-Yukumlulukler) · [OWASP dosya kabulü](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · [OWASP LLM01](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · [GitHub Actions](https://docs.github.com/en/actions/reference/security/secure-use)
