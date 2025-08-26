import requests
import pandas as pd
import pyodbc

# 1. SQL bağlantısı
conn_str = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=SERVER;"
    "DATABASE=DATABASE;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
conn = pyodbc.connect(conn_str)
cursor = conn.cursor()

# 2. Tabloyu oluştur (ilk çalıştırmada)
cursor.execute("""
IF OBJECT_ID('KandilliDepremGünlük', 'U') IS NULL
    CREATE TABLE KandilliDepremGünlük (
        EarthquakeID NVARCHAR(50) PRIMARY KEY,
        Tarih DATETIME,
        Mag FLOAT,
        Derinlik FLOAT,
        Lat FLOAT,
        Lon FLOAT,
        Yer NVARCHAR(255),
        Il NVARCHAR(100)
    )
""")
conn.commit()

# 3. API’den veri çek
def fetch_kandilli(api_url):
    resp = requests.get(api_url, timeout=10)
    resp.raise_for_status()
    return resp.json().get("result", [])

live_data = fetch_kandilli("https://api.orhanaydogdu.com.tr/deprem/kandilli/live")
archive_data = fetch_kandilli("https://api.orhanaydogdu.com.tr/deprem/kandilli/archive")
all_data = live_data + archive_data

# 4. DataFrame’e dönüştür
records = []
for row in all_data:
    records.append({
        "EarthquakeID": row.get("earthquake_id"),
        "Tarih": row.get("date_time"),
        "Mag": row.get("mag"),
        "Derinlik": row.get("depth"),
        "Lat": row["geojson"]["coordinates"][1],
        "Lon": row["geojson"]["coordinates"][0],
        "Yer": row.get("title"),
        "Il": row.get("location_properties", {}).get("epiCenter", {}).get("name")
    })

df = pd.DataFrame(records)
print("📊 İlk 5 kayıt:")
print(df.head())

# 5. SQL’e yaz
for _, r in df.iterrows():
    cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM KandilliDepremGünlük WHERE EarthquakeID = ?)
        INSERT INTO KandilliDepremGünlük (EarthquakeID, Tarih, Mag, Derinlik, Lat, Lon, Yer, Il)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, r.EarthquakeID, r.EarthquakeID, r.Tarih, r.Mag, r.Derinlik, r.Lat, r.Lon, r.Yer, r.Il)

conn.commit()
cursor.close()
conn.close()

print(f"✅ {len(df)} kayıt SQL'e kaydedildi (KandilliDepremGünlük).")


