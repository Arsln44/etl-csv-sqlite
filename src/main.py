import argparse
import sys
import pandas as pd
from pathlib import Path
import sqlite3
import logging
import colorlog

def _parse_args(): # CLI tarafında kullanıcıdan girdi alabilmek için komutları, alınacak veri tipini ve komut açıklamasını belirttik.
    """CLI tarfında alıncacak argumanları tanımlar."""
    parser = argparse.ArgumentParser(
        prog="etl",
        description="Extract->Transform->Load (CLI tool)"
    )
    parser.add_argument("--input",required=True,type=Path,
                        help="Girdi CSV dosyası (example : data/input.csv)"
                        )
    parser.add_argument("--db",required=True,type=Path,
                        help="Çıkış SQLite dosyası (example : data/output.sqlite)"
                        )
    parser.add_argument("--table",default="users",
                        help="Tablo adı (default : users)"
                        )
    parser.add_argument("--show", action="store_true",
                    help="Veritabanındaki ilk kayıtları göster"
                    )
    parser.add_argument("--verbose", "-v",action="store_true",
                        help="Ayrıntılı log (DEBUG) aç"
                        )
    return parser.parse_args()

def _load_csv(csv_path : Path):
    """Verilen CSV dosyasını okur ve pandas DataFrame olark döndürür."""
    try:
        df = pd.read_csv(csv_path)
        # düzeltildi: logging mesajı önce format string, sonra argümanlar
        logging.info("%s satır okundu: %s", len(df), csv_path.name)
        return df
    except Exception as e:
        logging.error("CSV okunamadı: %s -> %s", csv_path, e)
        sys.exit(1)

def _transform_df(df: pd.DataFrame) -> pd.DataFrame: # -> pd.Dataframe bir tip ipucu'dur (type hint) ne döndüreceğimi belirtiyorum
    """Kullanıcı verisi (name, age, city) içeren DataFrame üzerinde temel temizlik ve dönüşüm işlemleri yapar."""
    original_rows = len(df)

    # String değerlerindeki gereksiz boşlukları kaldıralım
    str_cols = df.select_dtypes(include="object").columns
    for col in str_cols:
        df[col] = df[col].str.strip()

    # Tüm boş (NaN) satırları kaldıralım
    df = df.dropna(how="all")

    # Boş string değerleri NaN'a döndürelim (örn: "", " ", "  ")
    df =df.replace(r"^\s*$", pd.NA, regex=True)

    # Eksik verileri olan satırları kaldıralım
    required_cols = [col for col in ["name","age","city"] if col in df.columns]
    if required_cols:
        df = df.dropna(subset=required_cols)

    # Age sütununu sayısal tipe döndürelim
    if "age" in df.columns:
        df["age"] = pd.to_numeric(df["age"], errors="coerce")
        df = df.dropna(subset=["age"])
    
    # Tekrar eden satırları kaldıralım
    df = df.drop_duplicates()

    # Transform raporu
    cleaned_rows = len(df)
    # düzeltildi: tek bir format string ve argümanlar
    logging.info("Temizlik tamamlandı: %s -> %s satır", original_rows, cleaned_rows)
    logging.info("Sütunlar: %s", list(df.columns))

    return df

def _load_to_sqlite(df: pd.DataFrame, db_path: Path, table_name: str):
    """Temizlenmiş DataFrame'i veritabanına yazar"""
    try:
        # Sql bağlantısı kuruyoruz
        with sqlite3.connect(db_path) as conn:
            logging.info("Veritabanına bağlanıldı: %s", db_path.name)

        # Veriyi tabloya yazıyoruz
        df.to_sql(table_name,conn,if_exists="replace",index=False)
        logging.info("Veri SQLite tablosuna yazıldı: %s", table_name)

        # Kaç satır yazıldığını logluyoruz
        logging.info("Yazılan satır sayısı: %s", len(df))

    except Exception as e:
        logging.error("SQLite yazma hatası: %s", e)
    
    finally:
        # Bağlantıyı kapatıyoruz
        if conn:
            conn.close()
            logging.info("Veritabanı bağlantısı kapatıldı.")

def _preview_table(db_path: Path, table_name: str, limit: int = 5):
    """Sqlite veritabanındaki belirtilen tablodan ilk N satırı ekrana yazdırır"""
    try:
       with sqlite3.connect(db_path) as conn: # conn değişkeni üzerinden veritabanı bağlantısı kurduk
           query = f"SELECT * FROM {table_name} LIMIT {limit};" # Tablodan veri görüntülemek için sorgu yazdık
           df_preview = pd.read_sql_query(query,conn)
           # düzeltildi: logging çağrısı doğru formatta
           logging.info("'%s' tablosundan ilk %s satır:", table_name, len(df_preview))
           print(df_preview)
    except Exception as e:
        logging.error("Önizleme alınamadı: %s", e)

def main():
    args = _parse_args()

    # DÜZELTME: logging konfigürasyonunu argüman alır almaz EN BAŞTA kuruyoruz
    logging.basicConfig(
        format="%(log_color)s %(levelname)s %(asctime)s %(message)s",
        datefmt="%H:%M:%S",
        level=logging.DEBUG if args.verbose else logging.INFO,
        force=True,  # varsa önceki handler'ları sıfırlamak için (garanti)
    )

    handler = colorlog.StreamHandler()
    handler.setFormatter(colorlog.ColoredFormatter(
        "%(log_color)s%(levelname)-6s%(reset)s %(asctime)s %(message)s",
        datefmt="%H:%M:%S",
        log_colors={
            "DEBUG" : "cyan",
            "INFO" : "green",
            "WARNING" : "yellow",
            "ERROR" : "red",
            "CRITICAL" : "bold_red",
        }
    ))

    logger = logging.getLogger()
    logger.handlers = []
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if args.verbose else logging.INFO)


    if not args.input.exists(): # input dosyasının varlığını kontrol ediyoruz
        logging.error("Girdi dosyaso bulunamadı: %s", args.input)
        sys.exit(1)
    
    if args.input.suffix.lower() != ".csv": # input dosyasının uzantısının uyumlu olup olmadığını kontrol ediyoruz
        logging.error("Girdi dosyası CSV formatında değil: %s", args.input.name)
        sys.exit(1)

    try: # Db klasörü var mı kontrol ediyoruz yoksa oluşturuyoruz
        parent_dir = args.db.parent
        if str(parent_dir) != "" and not parent_dir.exists(): # db'nin parent klasörü var mı kontrol ediyoruz
            parent_dir.mkdir(parents=True, exist_ok=True) # yoksa klasör oluşuturuyoruz
            logging.info("Db klasörü oluşturuldu: %s", parent_dir)
    except Exception as e:
        logging.error("Db klasörü oluşturulamadı: %s -> %s", args.db, e)
        sys.exit(1)

    df = _load_csv(args.input)
    logging.debug("Dataframe sütunları: %s", list(df.columns))

    df = _transform_df(df)
    logging.info("Son satır sayısı: %s", len(df))
    logging.info("Sütunlar: %s", list(df.columns))

    _load_to_sqlite(df, args.db, args.table)

    if args.show:
        _preview_table(args.db, args.table, limit=5)

if __name__ == "__main__":
    main()
