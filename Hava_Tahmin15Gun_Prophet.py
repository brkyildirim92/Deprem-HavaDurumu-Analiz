from datetime import datetime

import pandas as pd
import pyodbc
from prophet import Prophet

# 1. SQL Bağlantısı
conn_str = (
    "Driver={SQL Server};"
    "Server=SERVER;"  
    "Database=DATABASE;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
conn = pyodbc.connect(conn_str)

# 2. SQL'den günlük şehir bazlı sıcaklık ortalamalarını çek
query = """
SELECT 
    CAST(Tarih AS DATE) as HavaTarih,
    Şehir,
    CAST(AVG(Sıcaklık) AS INT) as OrtalamaSıcaklık
FROM HavaDurumu
GROUP BY CAST(Tarih AS DATE), Şehir
ORDER BY 1 DESC
"""
df = pd.read_sql(query, conn)

print("📊 İlk 5 kayıt:")
print(df.head())

# Tahmin sonuçlarını toplayacağımız DataFrame listesi
all_forecasts = []

# 3. Her şehir için Prophet modeli kur
for city, group in df.groupby("Şehir"):
    print(f"🤖 Şehir için model kuruluyor: {city}")

    # Prophet formatı
    df_prophet = group.rename(columns={
        "HavaTarih": "ds",
        "OrtalamaSıcaklık": "y"
    })

    # Prophet modeli
    model = Prophet()
    model.fit(df_prophet)

    # Gelecek 15 günü tahmin et
    future = model.make_future_dataframe(periods=15)
    forecast = model.predict(future)

    # SQL'e uygun hale getir
    forecast_to_sql = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].rename(
        columns={
            "ds": "Tarih",
            "yhat": "Tahmin",
            "yhat_lower": "AltSinir",
            "yhat_upper": "UstSinir"
        }
    )
    forecast_to_sql["Şehir"] = city

    # aşağıdaki kod ile sadece bugünden itibaren olanları tabloya getirir. İLK KODDA BU YOKTU.
    today = datetime.today().date()
    forecast_to_sql = forecast_to_sql[forecast_to_sql["Tarih"] >= pd.to_datetime(today)]
    all_forecasts.append(forecast_to_sql)

# 4. Bütün şehirleri birleştir
final_result = pd.concat(all_forecasts)

# 5. SQL'e yaz
cursor = conn.cursor()

# Tabloyu oluştur (şehir sütunu ekliyoruz!)
cursor.execute("""
IF OBJECT_ID('Hava_Tahmin15Gun_Prophet', 'U') IS NULL
    CREATE TABLE Hava_Tahmin15Gun_Prophet (
        Tarih DATE,
        Şehir NVARCHAR(100),
        Tahmin FLOAT,
        AltSinir FLOAT,
        UstSinir FLOAT
    )
""")

# Eski verileri sil
cursor.execute("TRUNCATE TABLE Hava_Tahmin15Gun_Prophet")

# Yeni tahminleri ekle
for index, row in final_result.iterrows():
    cursor.execute("""
        INSERT INTO Hava_Tahmin15Gun_Prophet(Tarih, Şehir, Tahmin, AltSinir, UstSinir)
        VALUES (?, ?, ?, ?, ?)
    """, row.Tarih.strftime("%Y-%m-%d"), row.Şehir, float(row.Tahmin), float(row.AltSinir), float(row.UstSinir))

conn.commit()
cursor.close()
conn.close()

print("✅ Şehir bazlı tahminler SQL'e kaydedildi (Hava_Tahmin15Gun_Prophet tablosu).")


