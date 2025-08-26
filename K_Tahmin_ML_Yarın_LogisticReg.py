import warnings
warnings.filterwarnings("ignore")

import pyodbc
import pandas as pd
import numpy as np
from datetime import timedelta

from sklearn.linear_model import PoissonRegressor, LogisticRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, r2_score, roc_auc_score, brier_score_loss

# =========================
# 0) AYARLAR
# =========================
SERVER   = r"SERVER"    # <-- sende neyse
DATABASE = "DATABASE"             # <-- sende neyse
TABLE_SRC = "KandilliDepremGünlük"      # kaynak tablo
TABLE_OUT = "K_Tahmin_ML_Yarın_LogisticReg"      # tahminlerin yazıldığı tablo

CONN_STR = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=SERVER;"
    "DATABASE=DATABASE;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

# =========================
# 1) VERİYİ ÇEK & ÖZETLE
# =========================
def load_raw():
    conn = pyodbc.connect(CONN_STR)
    df = pd.read_sql(f"""
        SELECT Tarih, Mag, Derinlik, Lat, Lon, Il
        FROM {TABLE_SRC}
        WHERE Tarih IS NOT NULL
    """, conn)
    conn.close()
    df["Tarih"] = pd.to_datetime(df["Tarih"])
    df["gun"] = df["Tarih"].dt.date
    return df

def build_daily(df):
    grp = df.groupby("gun").agg(
        DepremSayisi=("Mag","count"),
        MaxMag=("Mag","max"),
        OrtMag=("Mag","mean")
    ).reset_index()
    grp["gun"] = pd.to_datetime(grp["gun"])
    grp = grp.sort_values("gun")

    # eksik günleri 0 ile doldur
    full = pd.DataFrame({"gun": pd.date_range(grp["gun"].min(), grp["gun"].max(), freq="D")})
    grp = full.merge(grp, on="gun", how="left").fillna({"DepremSayisi":0, "MaxMag":0.0, "OrtMag":0.0})
    return grp

def add_features_daily(g):
    g = g.copy()
    g["dow"] = g["gun"].dt.dayofweek
    g["month"] = g["gun"].dt.month
    # rolling öznitelikler
    for w in [3,7,14]:
        g[f"roll_sum_{w}"] = g["DepremSayisi"].rolling(w, min_periods=1).sum().shift(1)
        g[f"roll_mean_{w}"] = g["DepremSayisi"].rolling(w, min_periods=1).mean().shift(1)
        g[f"roll_maxmag_{w}"] = g["MaxMag"].rolling(w, min_periods=1).max().shift(1)

    # hedefler
    g["y_count"] = g["DepremSayisi"]
    g["M4plus_today"] = (g["MaxMag"] >= 4.0).astype(int)
    g["y_M4plus_next"] = g["M4plus_today"].shift(-1)  # yarın etiketi
    return g

# =========================
# 2) MODELLER
# =========================
def train_poisson(df_feat):
    d = df_feat.dropna().copy()
    split_idx = int(len(d)*0.8)
    train = d.iloc[:split_idx]
    test = d.iloc[split_idx:]

    X_cols_num = [c for c in d.columns if c.startswith("roll_")]
    X_cols_cat = ["dow","month"]

    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), X_cols_cat),
        ("num", "passthrough", X_cols_num)
    ])

    model = Pipeline([
        ("prep", pre),
        ("clf", PoissonRegressor(alpha=0.01, max_iter=1000))
    ])

    model.fit(train[X_cols_cat+X_cols_num], train["y_count"])
    pred = model.predict(test[X_cols_cat+X_cols_num])

    mae = mean_absolute_error(test["y_count"], pred)
    # R2 güvenli
    r2 = r2_score(test["y_count"], pred) if np.var(test["y_count"]) > 0 else float("nan")
    print(f"📈 Poisson — MAE: {mae:.3f} | R2: {r2 if pd.notna(r2) else 'n/a'}")
    return model

def train_logit(df_feat):
    d = df_feat.dropna().copy()
    X_cols_num = [c for c in d.columns if c.startswith("roll_")] + ["MaxMag","OrtMag","DepremSayisi"]
    X_cols_cat = ["dow","month"]

    split_idx = int(len(d)*0.8)
    train = d.iloc[:split_idx]
    test = d.iloc[split_idx:]

    y_train = train["y_M4plus_next"].astype(int)

    # sınıf çeşitliliği kontrolü
    uniq = y_train.nunique()
    pos_rate = y_train.mean()
    print(f"🧪 Lojistik sınıf sayısı: {uniq} | pozitif oranı: {pos_rate:.3f}")

    if uniq < 2:
        # tek sınıf → model yok, sabit olasılık (tarihi oran; muhtemelen 0.0)
        const_p = float(y_train.mean())  # 0.0 ya da 1.0
        print(f"⚠️ Lojistik eğitim atlandı (tek sınıf). P(M≥4) sabit={const_p:.3f}")
        return None, const_p, X_cols_cat + X_cols_num

    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), X_cols_cat),
        ("num", "passthrough", X_cols_num)
    ])

    logit = Pipeline([
        ("prep", pre),
        ("clf", LogisticRegression(max_iter=500, class_weight="balanced"))
    ])

    logit.fit(train[X_cols_cat+X_cols_num], y_train)
    proba = logit.predict_proba(test[X_cols_cat+X_cols_num])[:,1]

    auc = roc_auc_score(test["y_M4plus_next"], proba) if test["y_M4plus_next"].nunique()==2 else float("nan")
    brier = brier_score_loss(test["y_M4plus_next"], proba)
    print(f"🔮 Logistic — AUC: {auc if pd.notna(auc) else 'n/a'} | Brier: {brier:.3f}")
    return logit, None, X_cols_cat + X_cols_num

# =========================
# 3) TAHMİN ÜRET & SQL
# =========================
def ensure_out_table():
    conn = pyodbc.connect(CONN_STR)
    cur = conn.cursor()
    cur.execute(f"""
    IF OBJECT_ID('{TABLE_OUT}', 'U') IS NULL
        CREATE TABLE {TABLE_OUT} (
            Tarih DATE PRIMARY KEY,
            GunlukTahmin FLOAT,          -- beklenen deprem sayısı (Poisson)
            P_M4plus FLOAT               -- yarın M≥4 olasılığı
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

def write_predictions(tarih, yhat_count, p_m4):
    conn = pyodbc.connect(CONN_STR)
    cur = conn.cursor()
    cur.execute(f"""
        MERGE {TABLE_OUT} AS tgt
        USING (SELECT ? AS Tarih) AS src
        ON tgt.Tarih = src.Tarih
        WHEN MATCHED THEN
            UPDATE SET GunlukTahmin = ?, P_M4plus = ?
        WHEN NOT MATCHED THEN
            INSERT (Tarih, GunlukTahmin, P_M4plus)
            VALUES (?, ?, ?);
    """, tarih, float(yhat_count), float(p_m4),
         tarih, float(yhat_count), float(p_m4))
    conn.commit()
    cur.close()
    conn.close()

def main():
    print("📡 Veri yükleniyor…")
    raw = load_raw()
    if raw.empty:
        print("⚠️ Kaynak tabloda veri yok. Önce KandilliDepremGünlük’ü doldur.")
        return

    daily = build_daily(raw)
    feats = add_features_daily(daily)

    print("🤖 Modeller eğitiliyor…")
    pois = train_poisson(feats)
    logi, const_p, used_cols = train_logit(feats)

    # Son gün + 1 gün için özellik seti
    last = feats.tail(1).copy()
    tomorrow = last["gun"].iloc[0] + pd.Timedelta(days=1)

    tmp = last.copy()
    tmp["gun"] = tomorrow
    tmp["dow"] = tmp["gun"].dt.dayofweek
    tmp["month"] = tmp["gun"].dt.month

    # Poisson tahmini
    Xp_cols = [c for c in feats.columns if c.startswith("roll_")]
    yhat_count = pois.predict(tmp[["dow","month"] + Xp_cols])[0]

    # Lojistik tahmini (varsa model, yoksa sabit)
    if logi is None:
        p_m4 = const_p
    else:
        p_m4 = logi.predict_proba(tmp[used_cols])[:,1][0]

    print(f"🗓 Tahmin ({tomorrow.date()}): Günlük≈{yhat_count:.2f}, P(M≥4)≈{p_m4:.2%}")

    ensure_out_table()
    write_predictions(tomorrow.date(), yhat_count, p_m4)
    print(f"✅ Tahminler SQL’e yazıldı → {TABLE_OUT}")

    print(f"✅ Tahminler SQL’e yazıldı → {TABLE_OUT}")


    print("\n🔎 Son 3 gün (model veri tablosu):")
    print(daily.tail(3)[["gun", "DepremSayisi", "MaxMag"]])

    print(f"\n🗓 Tahmin edilen gün: {tomorrow.date()} "
          f"(kıyaslamayı bugünün gerçekleşeniyle değil, yarın çıkacak gerçekle yap)")

if __name__ == "__main__":
    main()
