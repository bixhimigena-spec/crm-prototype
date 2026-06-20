# -*- coding: utf-8 -*-
"""
main.py
-------
FastAPI backend i prototipit CRM+RFM.

Ofron endpoints REST për dashboard-in. Përputhet me arkitekturën
tre-shtresore të Kap. 3.3: kjo është shtresa e logjikës së biznesit.

Endpoints:
  GET  /api/health             — verifikon që API-ja po funksionon
  GET  /api/kpi                — KPI agregate (kartat e dashboard-it)
  GET  /api/segments           — shpërndarja e segmenteve (n, %, të ardhura)
  GET  /api/customers          — lista e klientëve me filtra (segment, top)
  GET  /api/customer/{cid}     — detaje për një klient
  GET  /api/pareto             — kurba Pareto e të ardhurave
  GET  /api/monthly-revenue    — të ardhurat mujore
  GET  /api/pv1                — krahasimi RFM vs naive (PV1)
  POST /api/recompute          — rikalibrim K-means me k të dhënë

Nis: uvicorn main:app --reload --port 8000
"""

from typing import Optional, List
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd

import database as db
from rfm_engine import (calculate_rfm, segment_with_kmeans,
                        compare_rfm_vs_naive, aggregate_kpis)


# ============================================================
# CACHE NË MEMORJE
# ------------------------------------------------------------
# Transaksionet (397k rreshta) ngarkohen vetëm njëherë në fillim;
# çdo endpoint më pas merr referencë direkte → përgjigjet < 50 ms.
# Cache invalidohet vetëm kur /api/recompute thirret.
# ============================================================

_cache: dict = {"transactions": None, "rfm": None}


def _ensure_cache():
    """Ngarkon (ose rifresko) cache-në nga SQLite."""
    if not db.is_initialized():
        raise HTTPException(503, "Baza nuk është e inicializuar. "
                                 "Xhiro 'python ingest.py' së pari.")
    if _cache["transactions"] is None:
        _cache["transactions"] = db.load_transactions()
        _cache["rfm"] = db.load_rfm()
    return _cache["transactions"], _cache["rfm"]


def _invalidate_cache():
    _cache["transactions"] = None
    _cache["rfm"] = None


from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app):
    """Pre-ngarko cache-në në startup që thirrjet e para të jenë të shpejta."""
    if db.is_initialized():
        try:
            _ensure_cache()
            print(f"[startup] Cache u ngarkua: "
                  f"{len(_cache['transactions']):,} transaksione, "
                  f"{len(_cache['rfm']):,} klientë.")
        except Exception as e:
            print(f"[startup] Cache nuk u parangarkua: {e}")
    yield


app = FastAPI(
    lifespan=lifespan,
    title="CRM+RFM Prototype API",
    description=("Prototip për tezën e diplomës MSh — Migena Bixhi, "
                 "Tirana Business University College, 2026"),
    version="1.0.0",
)

# CORS: lejon Dash në portin 8050 të komunikojë me API-në në 8000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8050", "http://127.0.0.1:8050"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# MODELET PYDANTIC
# ============================================================

class CustomerOut(BaseModel):
    CustomerID: str
    recency: int
    frequency: int
    monetary: float
    segment: str
    RFM_score: str


class SegmentSummary(BaseModel):
    segment: str
    n_customers: int
    pct_customers: float
    total_revenue: float
    pct_revenue: float
    avg_recency: float
    avg_frequency: float
    avg_monetary: float


class RecomputeRequest(BaseModel):
    n_clusters: int = 4


# ============================================================
# ENDPOINTS
# ============================================================

@app.get("/api/health")
def health():
    """Kontroll i shpejtë: API-ja po xhiron dhe baza është e gatshme."""
    return {
        "status": "ok",
        "database_initialized": db.is_initialized(),
        "version": "1.0.0",
    }


@app.get("/api/kpi")
def kpi():
    """KPI agregate për kartat e dashboard-it."""
    df, rfm = _ensure_cache()
    return aggregate_kpis(df, rfm)


@app.get("/api/segments", response_model=List[SegmentSummary])
def segments():
    """Shpërndarja e segmenteve për grafikët dhe tabelën."""
    _, rfm = _ensure_cache()
    total_n = len(rfm)
    total_rev = rfm["monetary"].sum()

    grouped = rfm.groupby("segment").agg(
        n_customers=("CustomerID", "count"),
        total_revenue=("monetary", "sum"),
        avg_recency=("recency", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_monetary=("monetary", "mean"),
    ).reset_index()

    grouped["pct_customers"] = grouped["n_customers"] / total_n * 100
    grouped["pct_revenue"] = grouped["total_revenue"] / total_rev * 100
    grouped = grouped.sort_values("total_revenue", ascending=False)
    return grouped.round(2).to_dict(orient="records")


@app.get("/api/customers")
def customers(segment: Optional[str] = Query(None),
              top: int = Query(50, ge=1, le=5000),
              sort_by: str = Query("monetary", pattern="^(monetary|recency|frequency)$")):
    """Lista e klientëve me filtër segmenti dhe radhitje."""
    _, rfm = _ensure_cache()
    if segment and segment != "all":
        rfm = rfm[rfm["segment"] == segment]

    ascending = (sort_by == "recency")  # për recency, më i ulët = më i mirë
    rfm = rfm.sort_values(sort_by, ascending=ascending).head(top)

    cols = ["CustomerID", "recency", "frequency", "monetary",
            "segment", "RFM_score"]
    return rfm[cols].to_dict(orient="records")


@app.get("/api/customer/{customer_id}")
def customer_detail(customer_id: str):
    """Detaje për një klient specifik."""
    df, rfm = _ensure_cache()
    rec = rfm[rfm["CustomerID"] == customer_id]
    if rec.empty:
        raise HTTPException(404, f"Klienti '{customer_id}' nuk u gjet.")

    history = df[df["CustomerID"] == customer_id].sort_values("InvoiceDate")
    history = history.copy()
    history["InvoiceDate"] = history["InvoiceDate"].astype(str)

    return {
        "profile": rec.iloc[0].to_dict(),
        "n_transactions": len(history),
        "first_purchase": history["InvoiceDate"].min() if len(history) else None,
        "last_purchase": history["InvoiceDate"].max() if len(history) else None,
        "recent_orders": history.tail(10).to_dict(orient="records"),
    }


@app.get("/api/pareto")
def pareto():
    """Të dhëna për kurbën Pareto: % e klientëve vs % kumulative e të ardhurave."""
    _, rfm = _ensure_cache()
    rfm = rfm.sort_values("monetary", ascending=False).reset_index(drop=True)
    rev_cum = (rfm["monetary"].cumsum() / rfm["monetary"].sum() * 100).round(2)
    cust_pct = ((rfm.index + 1) / len(rfm) * 100).round(2)
    return {
        "customer_pct": cust_pct.tolist(),
        "cumulative_revenue_pct": rev_cum.tolist(),
    }


@app.get("/api/monthly-revenue")
def monthly_revenue():
    """Të ardhurat mujore për grafikun e trendit."""
    df, _ = _ensure_cache()
    m = (df.set_index("InvoiceDate")
           .groupby(pd.Grouper(freq="ME"))["TotalPrice"].sum())
    return {
        "months": [d.strftime("%Y-%m") for d in m.index],
        "revenue": [round(float(v), 2) for v in m.values],
    }


@app.get("/api/pv1")
def pv1():
    """Krahasimi RFM vs rregulli me një kriter — vlerësimi i PV1."""
    _, rfm = _ensure_cache()
    return compare_rfm_vs_naive(rfm)


@app.post("/api/recompute")
def recompute(req: RecomputeRequest):
    """Rikalibrim i K-means me numër të ndryshëm klusterash."""
    if req.n_clusters < 2 or req.n_clusters > 8:
        raise HTTPException(400, "n_clusters duhet të jetë midis 2 dhe 8.")

    df, _ = _ensure_cache()
    rfm = calculate_rfm(df)
    rfm = segment_with_kmeans(rfm, n_clusters=req.n_clusters)
    db.save_rfm(rfm)
    _invalidate_cache()  # forco rifreskimin në thirrjen e ardhshme
    return {
        "status": "recomputed",
        "n_clusters": req.n_clusters,
        "n_customers": len(rfm),
        "segments": rfm["segment"].value_counts().to_dict(),
    }


@app.get("/")
def root():
    return {
        "name": "CRM+RFM Prototype API",
        "thesis": "Bixhi, M. (2026). Integrimi i Data Analytics në Sistemet CRM. TBU.",
        "docs": "/docs",
        "endpoints": ["/api/health", "/api/kpi", "/api/segments",
                      "/api/customers", "/api/pareto",
                      "/api/monthly-revenue", "/api/pv1"],
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
