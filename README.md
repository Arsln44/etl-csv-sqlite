# Python ETL — CSV → SQLite

Bu proje, bir CSV dosyasındaki veriyi alıp (Extract), temizleyip (Transform) küçük bir SQLite veritabanına kaydeder (Load).  
Amaç:
1. CSV dosyasından veri almak (Extract)
2. Temizlik ve veri dönüşümü yapmak (Transform)
3. SQLite veritabanına yazmak (Load)
4. Loglama ile süreci takip etmek
5. Tablo önizlemesi ile doğrulama yapmak

---


## Kullanılan Teknolojiler ve Kütüphaneler

- **Python 3** – Projenin temel dili
- **pandas** – CSV okuma ve veri dönüşümü
- **sqlite3** – Veritabanı yönetimi
- **argparse** – CLI argümanlarını almak için
- **logging / colorlog** – Süreci loglamak ve renklendirmek
- **unittest** – Basit test sınıfı oluşturmak için

---


## Kullanım

### CSV → SQLite ETL çalıştırmak
```bash
python src/main.py --input data/input.csv --db data/users.sqlite --table users --show -v
```

**--input** : Girdi CSV dosyası

**--db** : Çıkış SQLite dosyası

**--table** : Veritabanındaki tablo adı (default: users)

**--show** : İlk birkaç satırı terminalde göster

**-v** / **--verbose** : Detaylı logları aç

---

## Testleri Çalıştırmak

```bash
python -m unittest discover tests
```
---

## Logging ve Renkler

1. DEBUG → Cyan

2. INFO → Green

3. WARNING → Yellow

4. ERROR → Red

5. CRITICAL → Bold Red