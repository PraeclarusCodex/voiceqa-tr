# Katkıda bulunma

En faydalı katkı, tekrarlanabilen küçük bir hata örneği ve beklenen davranıştır. Lütfen gerçek ses, müşteri bilgisi, gerçek telefon, kimlik, kart, kurum içi prosedür veya erişim anahtarı paylaşmayın. [Güvenlik sınırı](SECURITY.md) tüm katkılar için geçerlidir.

1. Kurgu bir Türkçe örnek yazın. Bir olumsuzluk, kişi eki, tutar veya kapsam dışı kullanım içersin. Beklenen olay kodu ve inceleme sırasını belirtin.
2. Önce hatayı gösteren testi ekleyin. İlgisiz bir cümle ve yakın anlamlı karşı örnekle de sınayın.
3. Değişikliğin daha önce doğru çalışan diğer örnekleri etkileyip etkilemediğini ölçün. Otomatik karar yetkisi eklemeyin.
4. `web/data.js` içeriğini elle değiştirmeyin. Kurallar değiştiğinde `python -m scripts.demo` ile üretin ve farkı inceleyin.

```sh
python -m pip install -e '.[api,test]'
ruff format --check .
ruff check .
python -m pytest -m 'not speech'
python -m scripts.demo --check
```

Ses deneyi öneriyorsanız model sürümünü, işletim sistemini, ses kaynağını, kullanım hakkını, koşulları ve başarısız örnekleri yazın. Farklı kaynakların sayılarını doğrudan karşılaştırmayın. Ham ses ve gerçek transkript yüklemeyin.
