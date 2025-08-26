
# 📊 Türkiye Deprem & Hava Durumu Analizi ve Tahmin Projesi  

## 🔹 Problem  
Türkiye’de günlük deprem ve hava durumu verileri farklı kaynaklarda tutuluyor. Bu verilerin bir araya getirilmesi, analiz edilmesi ve tahmin modelleriyle görselleştirilmesi hem afet yönetimi hem de şehir bazlı planlama için kritik önemde.  
Ama ham veri:  
- **API’lerden farklı formatlarda geliyor**  
- **Şehir bazında gün içinde tekrar eden ölçümler içeriyor**  
- **Kullanıcıya anlaşılır şekilde sunulmuyor**  

## 🔹 Çözüm  
Bu projede uçtan uca bir **data pipeline** ve **analitik raporlama sistemi** kuruldu:  
1. **Veri Toplama**  
   - AFAD & Kandilli Rasathanesi API → Deprem verileri  
   - OpenWeather API → Hava durumu verileri  
   - SQL Server üzerinde depolama  

2. **Veri İşleme (ETL)**  
   - Pandas & SQL sorgularıyla günlük ve şehir bazlı özet tablolar  
   - Tekilleştirme: her şehir için günlük ortalama sıcaklık  
   - Tarih formatlarının standardizasyonu  

3. **Makine Öğrenmesi**  
   - **Prophet** → Hava durumu için 15 günlük şehir bazlı tahmin  
   - **PoissonRegressor (sklearn)** → Günlük deprem sayısı tahmini (yarın için forecast + belirsizlik aralığı)  

4. **Görselleştirme (Power BI)**  
   - Şehir bazlı hava durumu tahminleri  
   - Günlük deprem trendleri  
   - Azure Maps → Türkiye haritasında depremler & hava durumu görselleştirmesi  
   - Kart & dilimleyicilerle şehir seçimine göre filtrelenebilen dashboard  

## 🔹 Kullanılan Teknolojiler  
- **Python:** Pandas, Prophet, scikit-learn, Matplotlib  
- **SQL Server:** Veri depolama & sorgulama  
- **Power BI:** Dashboard & interaktif raporlama  
- **Azure Maps:** Coğrafi görselleştirme  

## 🔹 Sonuç  
- Deprem & hava durumu verileri tek bir sistemde birleşti  
- Şehir bazlı tahminler Power BI’da kullanıcı dostu dashboard’a dönüştü  
- Tahmin modelleri (ML) + görselleştirme entegrasyonu ile **uçtan uca veri projesi** hazırlandı  

📌 Bu proje, **Data Engineering + Machine Learning + BI Visualization** yetkinliklerini birlikte gösteren bir örnektir.  
