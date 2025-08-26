import pandas as pd
import pyodbc
from sklearn.linear_model import PoissonRegressor
import datetime
import numpy as np

# 1. SQL Bağlantısı
conn_str = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=SERVER;"
    "DATABASE=DATABASE;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
conn = pyodbc.connect(conn_str)

# 2. SQL’den günlük deprem sayısı çek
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

# 3. Özellik (feature) oluştur
df['DepremTarihi'] = pd.to_datetime(df['DepremTarihi'])

df['year'] = df['DepremTarihi'].dt.year
df['month'] = df['DepremTarihi'].dt.month
df['day'] = df['DepremTarihi'].dt.day
df['weekday'] = df['DepremTarihi'].dt.weekday  # Pazartesi=0

X = df[['year', 'month', 'day', 'weekday']]
y = df['DepremSayisi']

# 4. Modeli eğit
model = PoissonRegressor()
model.fit(X, y)

# 5. Yarın için future_X oluştur
tomorrow = datetime.date.today() + datetime.timedelta(days=1)

future_X = pd.DataFrame([{
    "year": tomorrow.year,
    "month": tomorrow.month,
    "day": tomorrow.day,
    "weekday": tomorrow.weekday()
}])

# 6. Tahmin yap
yhat = model.predict(future_X)[0]
yhat_lower = yhat * 0.9
yhat_upper = yhat * 1.1

print(f"📈 Yarın ({tomorrow}) beklenen deprem sayısı: {yhat:.0f} (alt: {yhat_lower:.0f}, üst: {yhat_upper:.0f})")

# 7. SQL’e kaydet
cursor = conn.cursor()

cursor.execute("""
IF OBJECT_ID('K_Tahmin_ML_Yarın_PoissonReg', 'U') IS NULL
    CREATE TABLE K_Tahmin_ML_Yarın_PoissonReg (
        TahminTarihi DATE,
        Tahmin INT,
        TahminAlt INT,
        TahminUst INT
    )
""")

# Eski verileri sil
cursor.execute("TRUNCATE TABLE K_Tahmin_ML_Yarın_PoissonReg")

cursor.execute("""
    INSERT INTO K_Tahmin_ML_Yarın_PoissonReg (TahminTarihi, Tahmin, TahminAlt, TahminUst)
    VALUES (?, ?, ?, ?)
""", tomorrow, yhat, yhat_lower, yhat_upper)

conn.commit()
cursor.close()
conn.close()

print("✅ Yarın tahmini SQL'e kaydedildi (DepremTahmin_Yarin tablosu).")


