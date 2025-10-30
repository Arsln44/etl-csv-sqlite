import unittest
from pathlib import Path
import pandas as pd
import sqlite3
import gc
import time

# src içindeki fonksiyonları import et
from src.main import _load_csv, _transform_df, _load_to_sqlite, _preview_table

class TestETL(unittest.TestCase):
    """ETL sürecindeki temel fonksiyonları test eden sınıf."""

    def setUp(self):
        """Testlerden önce çalışır: küçük bir CSV üretiriz."""
        self.test_dir = Path("tests")
        self.test_dir.mkdir(exist_ok=True)

        self.test_csv_path = self.test_dir / "test_input.csv"
        df = pd.DataFrame({
            "name": ["Ali ", "Veli", " "],
            "age": ["25", "30", None],
            "city": ["Ankara", "İzmir", " "]
        })
        df.to_csv(self.test_csv_path, index=False)

        self.test_db_path = self.test_dir / "test_users.sqlite"
        self.table_name = "users"

    def tearDown(self):
        """
        Testten sonra oluşturulan kaynakları temizle.
        Windows'ta dosya kilitlenmesi olabileceği için önce
        olası bağlantıları kapatıp, daha sonra dosyayı silmeye çalışırız.
        """
        try:
            # Eğer bir sqlite bağlantısı açıksa kapatmaya çalış
            # (bu, açık bağlantıların kapanmasını tetikler)
            try:
                conn = sqlite3.connect(self.test_db_path)
                conn.close()
            except Exception:
                pass

            # garbage collector çalıştır (referansları temizlesin)
            gc.collect()

            # kısa ikinci şans (nadiren yardımcı olur)
            time.sleep(0.01)

            # dosyaları silmeye çalış
            if self.test_csv_path.exists():
                self.test_csv_path.unlink()
            if self.test_db_path.exists():
                self.test_db_path.unlink()
        except PermissionError as e:
            # Hala açıksa, hata mesajını yazdır ama testlerin devam etmesine izin ver
            # (geliştirme sırasında bunu loglayıp elle temizleyebilirsin)
            print("Uyarı: Test teardown sırasında dosya silinemedi (açık olabilir):", e)

    def test_load_csv(self):
        """CSV dosyası doğru yükleniyor mu test et"""
        df = _load_csv(self.test_csv_path)
        self.assertIsInstance(df, pd.DataFrame)
        self.assertEqual(len(df), 3)

    def test_transform_df(self):
        """Transform fonksiyonu temizlik yapıyor mu test et"""
        df = _load_csv(self.test_csv_path)
        df_clean = _transform_df(df)
        # " " içeren (sadece boş) name satırı temizlenmiş olmalı
        self.assertFalse(any(name == " " for name in df_clean.get("name", [])))
        # age sütunu sayısal olmuş mu?
        if "age" in df_clean.columns:
            self.assertIn(df_clean["age"].dtype.kind, "iuf")
        self.assertLessEqual(len(df_clean), len(df))

    def test_load_to_sqlite_and_preview(self):
        """Veri SQLite'a yazılıyor ve önizleme çalışıyor mu test et"""
        df = _load_csv(self.test_csv_path)
        df_clean = _transform_df(df)

        # load fonksiyonu çağrılır
        _load_to_sqlite(df_clean, self.test_db_path, self.table_name)

        # SQLite dosyası oluşmuş olmalı
        self.assertTrue(self.test_db_path.exists())

        # DB'yi açıp tablo satır sayısını kontrol et
        with sqlite3.connect(self.test_db_path) as conn:
            df_db = pd.read_sql_query(f"SELECT * FROM {self.table_name}", conn)
            self.assertEqual(len(df_db), len(df_clean))

        # preview fonksiyonunu çağır (hata fırlatmamalı)
        _preview_table(self.test_db_path, self.table_name, limit=2)


if __name__ == "__main__":
    unittest.main()
