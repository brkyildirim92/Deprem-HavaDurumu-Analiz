import requests
import pyodbc
from datetime import datetime, timedelta
import pytz


# SQL Server bağlantısı
conn = pyodbc.connect(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=SERVER;"
    "DATABASE=DATABASE;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
cursor = conn.cursor()

# Tabloyu oluştur (yoksa)
cursor.execute("""
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='earthquakes_tr' AND xtype='U')
CREATE TABLE earthquakes_tr (
    id INT IDENTITY(1,1) PRIMARY KEY,
    event_id NVARCHAR(50),
    event_time DATETIME,
    latitude FLOAT,
    longitude FLOAT,
    depth FLOAT,
    magnitude FLOAT,
    province NVARCHAR(100),
    district NVARCHAR(100),
    neighborhood NVARCHAR(100),
    location NVARCHAR(255)
)
""")
conn.commit()

# AFAD’tan veri çek
def fetch_afad():
    end = datetime.utcnow() + timedelta(hours=3)
    start = end - timedelta(days=90)
    url = f"https://deprem.afad.gov.tr/apiv2/event/filter?start={start.date()}&end={end.date()}&minmag=2.5&orderby=timedesc"

    print("📡 AFAD API çağrısı:", url)
    r = requests.get(url, timeout=15)
    r.raise_for_status()
    data = r.json()

    rows = []
    for row in data:
        rows.append((
            row.get("eventID"),
            row.get("date"),  # BURASI düzeltildi (eventDate yerine)
            float(row.get("latitude")),
            float(row.get("longitude")),
            float(row.get("depth")),
            float(row.get("magnitude")),
            row.get("province"),
            row.get("district"),
            row.get("neighborhood"),
            row.get("location")
        ))
    return rows

# SQL'e kaydet
def upsert_to_sql(rows):
    for r in rows:
        cursor.execute("""
        IF NOT EXISTS (SELECT 1 FROM earthquakes_tr WHERE event_id = ?)
        INSERT INTO earthquakes_tr (event_id, event_time, latitude, longitude, depth, magnitude, province, district, neighborhood, location)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, r[0], *r)
    conn.commit()
    print(f"✅ {len(rows)} kayıt SQL'e eklendi.")

def main():
    rows = fetch_afad()
    print(f"Toplam çekilen satır: {len(rows)}")
    if rows:
        print("Örnek kayıt:", rows[0])
        upsert_to_sql(rows)

if __name__ == "__main__":
    main()
