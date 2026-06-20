# -*- coding: utf-8 -*-
"""
database.py
-----------
Shtresa e të dhënave: SQLite + pandas.
Përputhet me arkitekturën tre-shtresore të përshkruar në Kap. 3.3 të punimit.

Funksionet:
  - inicializon bazën SQLite me skemat e nevojshme
  - ngarkon dataset-in e pastruar dhe RFM-në në cache
  - lexon në mënyrë të shpejtë rezultatet e ruajtura
"""

import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).parent / "crm_rfm.db"


def get_connection():
    """Hap (ose krijon) lidhjen me bazën e të dhënave."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_schema():
    """Krijo tabelat nëse nuk ekzistojnë."""
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS transactions (
            InvoiceNo   TEXT,
            StockCode   TEXT,
            Description TEXT,
            Quantity    INTEGER,
            InvoiceDate TEXT,
            UnitPrice   REAL,
            CustomerID  TEXT,
            Country     TEXT,
            TotalPrice  REAL
        );

        CREATE TABLE IF NOT EXISTS rfm_results (
            CustomerID TEXT PRIMARY KEY,
            recency    INTEGER,
            frequency  INTEGER,
            monetary   REAL,
            R_score    INTEGER,
            F_score    INTEGER,
            M_score    INTEGER,
            RFM_score  TEXT,
            cluster    INTEGER,
            segment    TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_rfm_segment
            ON rfm_results(segment);
        CREATE INDEX IF NOT EXISTS idx_rfm_monetary
            ON rfm_results(monetary);
    """)
    conn.commit()
    conn.close()


def save_transactions(df: pd.DataFrame):
    """Ruan dataset-in e pastruar në SQLite."""
    conn = get_connection()
    df_to_save = df.copy()
    df_to_save["InvoiceDate"] = df_to_save["InvoiceDate"].astype(str)
    # ruaj vetëm kolonat që ekzistojnë në skemë
    keep = ["InvoiceNo", "StockCode", "Description", "Quantity",
            "InvoiceDate", "UnitPrice", "CustomerID", "Country", "TotalPrice"]
    df_to_save = df_to_save[[c for c in keep if c in df_to_save.columns]]
    df_to_save.to_sql("transactions", conn,
                      if_exists="replace", index=False)
    conn.close()


def save_rfm(rfm: pd.DataFrame):
    """Ruan rezultatet e analizës RFM në SQLite."""
    conn = get_connection()
    cols = ["CustomerID", "recency", "frequency", "monetary",
            "R_score", "F_score", "M_score", "RFM_score",
            "cluster", "segment"]
    rfm[cols].to_sql("rfm_results", conn,
                     if_exists="replace", index=False)
    conn.close()


def load_rfm() -> pd.DataFrame:
    """Lexon rezultatet RFM nga baza."""
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM rfm_results", conn)
    conn.close()
    return df


def load_transactions() -> pd.DataFrame:
    """Lexon transaksionet nga baza."""
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM transactions", conn)
    conn.close()
    if "InvoiceDate" in df.columns:
        df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    return df


def is_initialized() -> bool:
    """Kontrollon nëse baza ka tashmë rezultate RFM."""
    if not DB_PATH.exists():
        return False
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM rfm_results")
        n = cur.fetchone()[0]
        conn.close()
        return n > 0
    except sqlite3.OperationalError:
        return False
