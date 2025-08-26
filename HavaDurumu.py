import requests
import pyodbc
import csv
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import folium


# 1️⃣ Ayarlar
API_KEY = "API_KEY"
SERVER = "SERVER"
DATABASE = "DATABASE"

# 2️⃣ Türkiye şehirleri ve koordinatları (enlem, boylam)
cities_coords = [
    {"Şehir": "Adana", "Lat": 37.0, "Lon": 35.321},
    {"Şehir": "Adıyaman", "Lat": 37.764, "Lon": 38.276},
    {"Şehir": "Afyonkarahisar", "Lat": 38.75, "Lon": 30.552},
    {"Şehir": "Ağrı", "Lat": 39.719, "Lon": 43.051},
    {"Şehir": "Amasya", "Lat": 40.65, "Lon": 35.833},
    {"Şehir": "Ankara", "Lat": 39.933, "Lon": 32.859},
    {"Şehir": "Antalya", "Lat": 36.896, "Lon": 30.713},
    {"Şehir": "Artvin", "Lat": 41.183, "Lon": 41.818},
    {"Şehir": "Aydın", "Lat": 37.844, "Lon": 27.845},
    {"Şehir": "Balıkesir", "Lat": 39.648, "Lon": 27.882},
    {"Şehir": "Bilecik", "Lat": 40.15, "Lon": 29.982},
    {"Şehir": "Bingöl", "Lat": 38.884, "Lon": 40.493},
    {"Şehir": "Bitlis", "Lat": 38.399, "Lon": 42.123},
    {"Şehir": "Bolu", "Lat": 40.739, "Lon": 31.611},
    {"Şehir": "Burdur", "Lat": 37.717, "Lon": 30.283},
    {"Şehir": "Bursa", "Lat": 40.195, "Lon": 29.060},
    {"Şehir": "Çanakkale", "Lat": 40.155, "Lon": 26.414},
    {"Şehir": "Çankırı", "Lat": 40.6, "Lon": 33.613},
    {"Şehir": "Çorum", "Lat": 40.55, "Lon": 34.95},
    {"Şehir": "Denizli", "Lat": 37.776, "Lon": 29.086},
    {"Şehir": "Diyarbakır", "Lat": 37.914, "Lon": 40.230},
    {"Şehir": "Edirne", "Lat": 41.677, "Lon": 26.555},
    {"Şehir": "Elazığ", "Lat": 38.674, "Lon": 39.226},
    {"Şehir": "Erzincan", "Lat": 39.75, "Lon": 39.5},
    {"Şehir": "Erzurum", "Lat": 39.904, "Lon": 41.267},
    {"Şehir": "Eskişehir", "Lat": 39.776, "Lon": 30.520},
    {"Şehir": "Gaziantep", "Lat": 37.066, "Lon": 37.383},
    {"Şehir": "Giresun", "Lat": 40.912, "Lon": 38.389},
    {"Şehir": "Gümüşhane", "Lat": 40.460, "Lon": 39.481},
    {"Şehir": "Hakkari", "Lat": 37.574, "Lon": 43.740},
    {"Şehir": "Hatay", "Lat": 36.202, "Lon": 36.160},
    {"Şehir": "Isparta", "Lat": 37.764, "Lon": 30.556},
    {"Şehir": "Mersin", "Lat": 36.800, "Lon": 34.641},
    {"Şehir": "İstanbul", "Lat": 41.008, "Lon": 28.978},
    {"Şehir": "İzmir", "Lat": 38.419, "Lon": 27.128},
    {"Şehir": "Kars", "Lat": 40.601, "Lon": 43.094},
    {"Şehir": "Kastamonu", "Lat": 41.378, "Lon": 33.775},
    {"Şehir": "Kayseri", "Lat": 38.731, "Lon": 35.478},
    {"Şehir": "Kırklareli", "Lat": 41.733, "Lon": 27.216},
    {"Şehir": "Kırşehir", "Lat": 39.142, "Lon": 34.170},
    {"Şehir": "Kocaeli", "Lat": 40.768, "Lon": 29.940},
    {"Şehir": "Konya", "Lat": 37.872, "Lon": 32.484},
    {"Şehir": "Kütahya", "Lat": 39.416, "Lon": 29.983},
    {"Şehir": "Malatya", "Lat": 38.355, "Lon": 38.309},
    {"Şehir": "Manisa", "Lat": 38.619, "Lon": 27.428},
    {"Şehir": "Kahramanmaraş", "Lat": 37.575, "Lon": 36.937},
    {"Şehir": "Mardin", "Lat": 37.321, "Lon": 40.734},
    {"Şehir": "Muğla", "Lat": 37.215, "Lon": 28.363},
    {"Şehir": "Muş", "Lat": 38.743, "Lon": 41.493},
    {"Şehir": "Nevşehir", "Lat": 38.624, "Lon": 34.719},
    {"Şehir": "Niğde", "Lat": 37.967, "Lon": 34.682},
    {"Şehir": "Ordu", "Lat": 40.985, "Lon": 37.878},
    {"Şehir": "Rize", "Lat": 41.020, "Lon": 40.521},
    {"Şehir": "Sakarya", "Lat": 40.756, "Lon": 30.378},
    {"Şehir": "Samsun", "Lat": 41.286, "Lon": 36.33},
    {"Şehir": "Siirt", "Lat": 37.944, "Lon": 41.933},
    {"Şehir": "Sinop", "Lat": 42.026, "Lon": 35.151},
    {"Şehir": "Sivas", "Lat": 39.747, "Lon": 37.014},
    {"Şehir": "Tekirdağ", "Lat": 40.978, "Lon": 27.515},
    {"Şehir": "Tokat", "Lat": 40.316, "Lon": 36.554},
    {"Şehir": "Trabzon", "Lat": 41.002, "Lon": 39.727},
    {"Şehir": "Tunceli", "Lat": 39.108, "Lon": 39.545},
    {"Şehir": "Şanlıurfa", "Lat": 37.167, "Lon": 38.795},
    {"Şehir": "Uşak", "Lat": 38.682, "Lon": 29.408},
    {"Şehir": "Van", "Lat": 38.501, "Lon": 43.415},
    {"Şehir": "Yozgat", "Lat": 39.818, "Lon": 34.814},
    {"Şehir": "Zonguldak", "Lat": 41.456, "Lon": 31.798},
    {"Şehir": "Aksaray", "Lat": 38.368, "Lon": 34.036},
    {"Şehir": "Bayburt", "Lat": 40.258, "Lon": 40.224},
    {"Şehir": "Karaman", "Lat": 37.181, "Lon": 33.215},
    {"Şehir": "Kırıkkale", "Lat": 39.846, "Lon": 33.515},
    {"Şehir": "Batman", "Lat": 37.887, "Lon": 41.132},
    {"Şehir": "Şırnak", "Lat": 37.0, "Lon": 42.461},
    {"Şehir": "Bartın", "Lat": 41.581, "Lon": 32.461},
    {"Şehir": "Ardahan", "Lat": 41.110, "Lon": 42.702},
    {"Şehir": "Iğdır", "Lat": 39.845, "Lon": 44.004},
    {"Şehir": "Yalova", "Lat": 40.650, "Lon": 29.266},
    {"Şehir": "Karabük", "Lat": 41.205, "Lon": 32.620},
    {"Şehir": "Kilis", "Lat": 36.716, "Lon": 37.114},
    {"Şehir": "Osmaniye", "Lat": 37.074, "Lon": 36.246},
    {"Şehir": "Düzce", "Lat": 40.843, "Lon": 31.156},
]

def run_once():

    # 3️⃣ SQL Bağlantısı
    conn = pyodbc.connect(f'DRIVER={{SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;')
    cursor = conn.cursor()

    # Tablo Yoksa Oluştur (varsa atla),
    cursor.execute('''
    IF OBJECT_ID('HavaDurumu', 'U') IS NULL
    CREATE TABLE HavaDurumu (
        ID INT IDENTITY(1,1) PRIMARY KEY,
        Şehir NVARCHAR(100),
        Sıcaklık FLOAT,
        Nem INT,
        HavaDurumu NVARCHAR(100),
        Tarih DATETIME
    )
    ''')
    conn.commit()

    # 4️⃣ Veri çekme ve SQL'e ekleme
    for city in cities_coords:
        lat = city["Lat"]
        lon = city["Lon"]
        url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric&lang=tr"
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            temp = data.get("main", {}).get("temp")
            humidity = data.get("main", {}).get("humidity")
            weather = data.get("weather")[0]["description"] if data.get("weather") else None
            obs_date = datetime.now()
            if temp is not None and humidity is not None and weather is not None:
                cursor.execute('''
                INSERT INTO HavaDurumu (Şehir, Sıcaklık, Nem, HavaDurumu, Tarih)
                VALUES (?, ?, ?, ?, ?)
                ''', city["Şehir"], temp, humidity, weather, obs_date)
                conn.commit()

    # 5️⃣ CSV kaydet
    df = pd.read_sql("SELECT * FROM HavaDurumu", conn)
    df.to_csv("turkey_weather.csv", index=False)

    # 6️⃣ Grafik: Sıcaklık dağılımı
    plt.figure(figsize=(15,7))
    plt.bar(df['Şehir'], df['Sıcaklık'], color='orange')
    plt.xticks(rotation=90)
    plt.ylabel('Sıcaklık (°C)')
    plt.title('Türkiye Şehirleri Sıcaklık Dağılımı')
    plt.tight_layout()
    plt.show()

    # 7️⃣ Türkiye Haritası
    map_tr = folium.Map(location=[38.9637, 35.2433], zoom_start=5)

    for _, row in df.iterrows():
        # df içindeki şehrin koordinatlarını cities_coords listesinden bul
        city_info = next((c for c in cities_coords if c["Şehir"] == row['Şehir']), None)
        if city_info:
            folium.CircleMarker(
                location=[city_info["Lat"], city_info["Lon"]],
                radius=6,
                color='red',
                fill=True,
                fill_color='red',
                popup=f"{row['Şehir']}: {row['Sıcaklık']}°C, {row['Nem']}"
            ).add_to(map_tr)

    map_tr.save("turkey_weather_map.html")

    conn.close()


def main():
    run_once()

if __name__ == "__main__":
    main()



