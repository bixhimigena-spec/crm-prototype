# -*- coding: utf-8 -*-
"""
rfm_engine.py
-------------
Logjika thelbësore e segmentimit RFM + K-means.
Përputhet 1:1 me ekstraktin e Aneksit A të punimit.

Autor: Migena Bixhi
Punim diplome MSh — Tirana Business University College, 2026
Udhëheqës: Dr. Endri Plasari
"""

import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


# ============================================================
# 1) PASTRIMI I DATASET-IT (Online Retail)
# ============================================================

def load_and_clean(path: str) -> pd.DataFrame:
    """
    Lexon dhe pastron dataset-in Online Retail.

    Parametri `path` mund të jetë .xlsx ose .csv. Funksioni:
      - heq rreshtat pa CustomerID
      - heq faturat e anuluara (InvoiceNo që fillon me 'C')
      - heq sasi/çmime jopozitive
      - normalizon datën dhe shton kolonën TotalPrice
    """
    if path.lower().endswith((".xlsx", ".xls")):
        df = pd.read_excel(path)
    else:
        try:
            df = pd.read_csv(path, encoding="ISO-8859-1")
        except UnicodeDecodeError:
            df = pd.read_csv(path, encoding="utf-8")

    # normalizo emrat e kolonave
    rename = {}
    for c in df.columns:
        k = c.strip().lower().replace(" ", "").replace("_", "")
        if k in ("customerid", "customer"):
            rename[c] = "CustomerID"
        elif k in ("invoiceno", "invoice"):
            rename[c] = "InvoiceNo"
        elif k in ("invoicedate", "date"):
            rename[c] = "InvoiceDate"
        elif k in ("unitprice", "price"):
            rename[c] = "UnitPrice"
        elif k == "quantity":
            rename[c] = "Quantity"
        elif k == "country":
            rename[c] = "Country"
    df = df.rename(columns=rename)

    n0 = len(df)
    df = df.dropna(subset=["CustomerID"]).copy()
    df["InvoiceNo"] = df["InvoiceNo"].astype(str)
    df = df[~df["InvoiceNo"].str.startswith("C")]
    df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df = df.dropna(subset=["InvoiceDate"])
    df["CustomerID"] = df["CustomerID"].astype(float).astype(int).astype(str)
    df["TotalPrice"] = df["Quantity"] * df["UnitPrice"]

    print(f"[pastrimi] {n0:,} → {len(df):,} rreshta të vlefshëm  "
          f"({df['CustomerID'].nunique():,} klientë unikë).")
    return df


# ============================================================
# 2) LLOGARITJA RFM  (përputhet me Aneksin A)
# ============================================================

def calculate_rfm(data: pd.DataFrame,
                  date_col: str = "InvoiceDate",
                  amount_col: str = "TotalPrice",
                  customer_col: str = "CustomerID",
                  invoice_col: str = "InvoiceNo",
                  reference_date=None) -> pd.DataFrame:
    """Llogarit R, F, M dhe i shkallëzon 1-5 për secilin klient."""
    if reference_date is None:
        reference_date = data[date_col].max() + pd.Timedelta(days=1)

    rfm = data.groupby(customer_col).agg(
        recency=(date_col, lambda x: (reference_date - x.max()).days),
        frequency=(invoice_col, "nunique"),
        monetary=(amount_col, "sum"),
    ).reset_index()

    rfm["R_score"] = pd.qcut(rfm["recency"], q=5,
                             labels=[5, 4, 3, 2, 1],
                             duplicates="drop").astype(int)
    rfm["F_score"] = pd.qcut(rfm["frequency"].rank(method="first"), q=5,
                             labels=[1, 2, 3, 4, 5],
                             duplicates="drop").astype(int)
    rfm["M_score"] = pd.qcut(rfm["monetary"].rank(method="first"), q=5,
                             labels=[1, 2, 3, 4, 5],
                             duplicates="drop").astype(int)
    rfm["RFM_score"] = (rfm["R_score"].astype(str)
                        + rfm["F_score"].astype(str)
                        + rfm["M_score"].astype(str))
    return rfm


# ============================================================
# 3) SEGMENTIMI ME K-MEANS  (përputhet me Aneksin A)
# ============================================================

def segment_with_kmeans(rfm: pd.DataFrame,
                        n_clusters: int = 4,
                        random_state: int = 42) -> pd.DataFrame:
    """
    K-means clustering (k=4 si default) mbi vlerat RFM të standardizuara.

    Klusterët emërtohen sipas score-it total (R+F+M) të qendrave:
      më i lartë → Champions
      i mesëm i lartë → Loyal
      i mesëm i ulët → Potential
      më i ulët → At Risk
    """
    scaler = StandardScaler()
    features = scaler.fit_transform(rfm[["R_score", "F_score", "M_score"]])
    kmeans = KMeans(n_clusters=n_clusters,
                    random_state=random_state, n_init=10)

    rfm = rfm.copy()
    rfm["cluster"] = kmeans.fit_predict(features)

    # emërto klusterët sipas score-it total mesatar
    centroids = rfm.groupby("cluster")[
        ["R_score", "F_score", "M_score"]].mean().sum(axis=1)
    order = centroids.sort_values(ascending=False).index.tolist()
    base_names = ["Champions", "Loyal", "Potential", "At Risk",
                  "Hibernating", "Need Attention", "New", "Other"]
    mapping = {cl: base_names[i] for i, cl in enumerate(order)}
    rfm["segment"] = rfm["cluster"].map(mapping)

    return rfm


# ============================================================
# 4) METRIKA TË NDIHMËSE PËR VLERËSIMIN (PV1, PV2)
# ============================================================

def silhouette_scan(rfm: pd.DataFrame, k_min: int = 2, k_max: int = 8,
                    random_state: int = 42) -> dict:
    """Llogarit silhouette për k=2..k_max. E dobishme për Aneks B."""
    X = StandardScaler().fit_transform(rfm[["R_score", "F_score", "M_score"]])
    rezultate = {}
    for k in range(k_min, k_max + 1):
        km = KMeans(n_clusters=k, random_state=random_state, n_init=10)
        rezultate[k] = float(silhouette_score(X, km.fit_predict(X)))
    return rezultate


def compare_rfm_vs_naive(rfm: pd.DataFrame, top_percent: float = 0.20) -> dict:
    """
    Krahasimi për PV1: segmentet Champions e Loyal kundrejt
    rregullit me një kriter (top-20% sipas monetary).
    """
    prag = rfm["monetary"].quantile(1 - top_percent)
    rfm = rfm.copy()
    rfm["naive_vip"] = rfm["monetary"] >= prag
    rfm["rfm_vip"] = rfm["segment"].isin(["Champions"])

    te_dyja = int(((rfm["naive_vip"]) & (rfm["rfm_vip"])).sum())
    vetem_naive = int(((rfm["naive_vip"]) & (~rfm["rfm_vip"])).sum())
    vetem_rfm = int(((~rfm["naive_vip"]) & (rfm["rfm_vip"])).sum())

    return {
        "dakord": te_dyja,
        "vetem_naive_false_positives": vetem_naive,
        "vetem_rfm_premtues": vetem_rfm,
        "totali_klientë": int(len(rfm)),
        "perqindja_e_humbur_nga_naive": round(vetem_rfm / len(rfm) * 100, 2),
    }


def aggregate_kpis(df: pd.DataFrame, rfm: pd.DataFrame) -> dict:
    """KPI agregate për dashboard-in."""
    return {
        "total_revenue": float(df["TotalPrice"].sum()),
        "n_customers": int(rfm["CustomerID"].nunique()),
        "n_orders": int(df["InvoiceNo"].nunique()),
        "avg_order_value": float(df["TotalPrice"].sum()
                                 / df["InvoiceNo"].nunique()),
        "repeat_rate_pct": round(float((rfm["frequency"] > 1).mean() * 100), 1),
    }
