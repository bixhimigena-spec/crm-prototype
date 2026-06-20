#!/usr/bin/env bash
# run.sh — Nis prototipin CRM+RFM në mënyrë të integruar.
# Përdorimi: bash run.sh

set -e

# 1) Verifikim Python
if ! command -v python3 >/dev/null 2>&1; then
    echo "GABIM: python3 nuk u gjet. Instalo Python 3.10+ dhe riprovo."
    exit 1
fi

# 2) Krijo virtual environment nëse mungon
if [ ! -d ".venv" ]; then
    echo "[setup] Po krijoj virtualenv ..."
    python3 -m venv .venv
fi

# 3) Aktivizo dhe instalo varësitë
source .venv/bin/activate
echo "[setup] Po instaloj varësitë ..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

# 4) Inicializim i bazës (vetëm hera e parë)
if [ ! -f "crm_rfm.db" ]; then
    if [ ! -f "Online_Retail.xlsx" ]; then
        echo "GABIM: Mungon Online_Retail.xlsx"
        echo "Shkarko dataset-in nga Kaggle/UCI dhe vendose ne kete dosje."
        exit 1
    fi
    echo "[setup] Po inicializoj bazën e të dhënave ..."
    python ingest.py Online_Retail.xlsx
fi

# 5) Nis FastAPI në background dhe Dash në foreground
echo ""
echo "============================================================"
echo " Po nisen shërbimet:"
echo "   • FastAPI:  http://127.0.0.1:8000  (dokumentim: /docs)"
echo "   • Dashboard: http://127.0.0.1:8050"
echo "============================================================"
echo ""

uvicorn main:app --host 127.0.0.1 --port 8000 &
API_PID=$!
trap "kill $API_PID 2>/dev/null" EXIT

sleep 2
python app.py
