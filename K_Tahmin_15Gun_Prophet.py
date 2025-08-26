import pandas as pd
import pyodbc
from prophet import Prophet
import matplotlib.pyplot as plt

# 1. SQL Bağlantısı
conn_str = (
    "Driver={SQL Server};"
    "Server=SERVER;"  
    "Database=DATABASE;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
conn = pyodbc.connect(conn_str)

# 2. SQL'den günlük deprem sayısını çek
query = """
SELECT 
    CAST(Tarih AS DATE) as DepremTarihi,
    COUNT(*) as DepremSayisi
FROM KandilliDepremGünlük
GROUP BY CAST(Tarih AS DATE)
ORDER BY DepremTarihi
"""
df = pd.read_sql(query, conn)

print("📊 İlk 5 kayıt:")
print(df.head())

# 3. Prophet için uygun formata dönüştür
df_prophet = df.rename(columns={"DepremTarihi": "ds", "DepremSayisi": "y"})

# 4. Prophet modeli kur
model = Prophet()
model.fit(df_prophet)

# 5. Gelecek 15 günü tahmin et
future = model.make_future_dataframe(periods=15)
forecast = model.predict(future)

# 6. Grafik çiz
fig1 = model.plot(forecast)
plt.title("Türkiye Günlük Deprem Sayısı Tahmini (Prophet)")
plt.xlabel("Tarih")
plt.ylabel("Deprem Sayısı")
plt.show()

# 7. Tahminleri SQL'e kaydetmek için kolon adlarını değiştir
forecast_to_sql = forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].rename(
    columns={
        "ds": "Tarih",
        "yhat": "Tahmin",
        "yhat_lower": "AltSinir",
        "yhat_upper": "UstSinir"
    }
)

cursor = conn.cursor()

# Tabloyu oluştur
cursor.execute("""
IF OBJECT_ID('K_Tahmin_15Gun_Prophet', 'U') IS NULL
    CREATE TABLE K_Tahmin_15Gun_Prophet (
        Tarih DATE,
        Tahmin FLOAT,
        AltSinir FLOAT,
        UstSinir FLOAT
    )
""")

# Eski verileri sil
cursor.execute("TRUNCATE TABLE K_Tahmin_15Gun_Prophet")

# Yeni tahminleri ekle
for index, row in forecast_to_sql.iterrows():
    cursor.execute("""
        INSERT INTO K_Tahmin_15Gun_Prophet (Tarih, Tahmin, AltSinir, UstSinir)
        VALUES (?, ?, ?, ?)
    """, row.Tarih.strftime("%Y-%m-%d"), float(row.Tahmin), float(row.AltSinir), float(row.UstSinir))

conn.commit()
cursor.close()
conn.close()

print("✅ Tahminler SQL'e kaydedildi (DepremTahmin tablosu).")

