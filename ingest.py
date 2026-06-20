# -*- coding: utf-8 -*-
"""
ingest.py
---------
Skript një-përdorimësh që:
  1. lexon dhe pastron dataset-in Online Retail
  2. llogarit RFM-në dhe segmentet me K-means
  3. i ruan të dyja në bazën SQLite

Përdorimi:
    python ingest.py data/Online_Retail.xlsx
"""

import sys
from pathlib import Path

from rfm_engine import (load_and_clean, calculate_rfm,
                        segment_with_kmeans, silhouette_scan,
                        compare_rfm_vs_naive, aggregate_kpis)
import database as db


def main(data_path: str):
    print("=" * 60)
    print(" CRM+RFM PROTOTIP — Ngarkimi i të dhënave dhe analiza")
    print("=" * 60)

    if not Path(data_path).exists():
        print(f"GABIM: Nuk gjendet file-i '{data_path}'.")
        print("Vendos Online_Retail.xlsx ne te njejten dosje me kodin")
        print("ose specifiko shtegun: python ingest.py rruga/te/Online_Retail.xlsx")
        sys.exit(1)

    print(f"\n[1/4] Po pastrohet dataset-i: {data_path}")
    df = load_and_clean(data_path)

    print("\n[2/4] Po llogariten metrikat RFM ...")
    rfm = calculate_rfm(df)
    print(f"      {len(rfm):,} klientë me R/F/M të llogaritura.")

    print("\n[3/4] Po aplikohet K-means (k=4, random_state=42) ...")
    rfm = segment_with_kmeans(rfm, n_clusters=4)
    print("      Shpërndarja sipas segmentit:")
    for seg, sub in rfm.groupby("segment"):
        rev = sub["monetary"].sum()
        print(f"        {seg:12s}  n={len(sub):>5d}   "
              f"të ardhura = £{rev:>12,.0f}")

    print("\n[4/4] Po ruhen rezultatet në SQLite ...")
    db.init_schema()
    db.save_transactions(df)
    db.save_rfm(rfm)
    print(f"      Baza e të dhënave: {db.DB_PATH}")

    # Raporte për Aneks B
    print("\n--- Raporte për Aneks B ---")
    sil = silhouette_scan(rfm)
    print("Silhouette scan:")
    for k, s in sil.items():
        print(f"  k={k}:  {s:.3f}")

    krahasimi = compare_rfm_vs_naive(rfm)
    print(f"\nPV1 — RFM vs rregulli me një kriter:")
    for k, v in krahasimi.items():
        print(f"  {k}: {v}")

    kpi = aggregate_kpis(df, rfm)
    print(f"\nKPI agregate:")
    for k, v in kpi.items():
        print(f"  {k}: {v}")

    print("\nGati. Tani mund të nisësh API-në me 'python main.py' "
          "dhe dashboard-in me 'python app.py'.")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "Online_Retail.xlsx"
    main(path)
