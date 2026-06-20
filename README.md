# Prototip CRM + RFM për NVM-të

**Punim diplome — Master i Shkencave në Inxhinieri Software**
*Migena Bixhi · Tirana Business University College · Qershor 2026*
*Udhëheqës shkencor: Dr. Endri Plasari*

> Ky depo përmban prototipin që shoqëron punimin e diplomës *"Integrimi i Data Analytics në Sistemet CRM: Prototip RFM dhe vlerësim i bazuar në simulim për NVM-të shqiptare"*. Është një **proof-of-concept teknik**, jo një produkt komercial.

![Dashboard preview](dashboard_preview.png)

---

## 1. Çfarë demonstron prototipi

Prototipi tregon **fizibilitetin teknik** të një sistemi CRM-analitik me kosto zero licencimi, që mund të ndërtohet nga një NVM me burime të kufizuara. Ai vlerëson dy pohime nga punimi:

- **PV1 — Cilësia e segmentimit.** Segmentimi RFM+K-means prodhon ndarje më të diferencuar të klientëve sesa renditja sipas një kriteri të vetëm (vlera monetare).
- **PV2 — Efikasiteti i workflow-it.** Dashboard-i redukton hapat e nevojshëm për nxjerrjen e një njohurie vendimmarrëse nga 6 hapa manualë në 2 hapa me filtër.

Të dy pohimet kontrollohen nëpërmjet vlerësimit të bazuar në simulim mbi dataset-in publik *Online Retail* (Chen, Sain & Guo, 2012).

---

## 2. Arkitektura

Sistemi ndjek modelin tre-shtresor (në përputhje me Kap. 3.3 të punimit):

```
┌─────────────────────────────────────────────┐
│  SHTRESA E PREZANTIMIT                      │
│  Plotly Dash  (port 8050)                   │   ← Përdoruesi
│  • KPI cards · grafikë · tabelë filtrash    │
└──────────────────┬──────────────────────────┘
                   │ HTTP (REST/JSON)
                   ▼
┌─────────────────────────────────────────────┐
│  SHTRESA E LOGJIKËS SË BIZNESIT             │
│  FastAPI + uvicorn  (port 8000)             │
│  • /api/kpi · /api/segments · /api/pareto … │
│  • rfm_engine.py: RFM + K-means (k=4)       │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│  SHTRESA E TË DHËNAVE                       │
│  SQLite + pandas                            │
│  • crm_rfm.db (krijohet automatikisht)      │
└─────────────────────────────────────────────┘
```

**Pa vendor lock-in:** çdo shtresë mund të zëvendësohet pa prekur të tjerat (p.sh. SQLite → PostgreSQL, Dash → React).

---

## 3. Skedarët

```
crm-rfm-prototype/
├── README.md              ← ky file
├── requirements.txt       ← varësitë Python (versione të fiksuara)
├── run.sh                 ← nisje me një komandë (Linux/macOS)
│
├── rfm_engine.py          ← logjika RFM + K-means (përputhet me Aneks A)
├── database.py            ← shtresa e të dhënave (SQLite)
├── ingest.py              ← skript një-përdorimësh: pastrim + ruajtje
├── main.py                ← FastAPI backend
├── app.py                 ← Plotly Dash frontend
│
├── dashboard_preview.png  ← screenshot i dashboard-it
└── crm_rfm.db             ← gjenerohet automatikisht nga ingest.py
```

Dataset-i `Online_Retail.xlsx` shkarkohet nga përdoruesi dhe vendoset në të njëjtën dosje me skedarët e kodit.

---

## 4. Si ta xhiroj

### 4.1 Përgatitja

- **Python ≥ 3.10**
- Dataset-i *Online Retail*: shkarko nga [Kaggle](https://www.kaggle.com/datasets/carrie1/ecommerce-data) ose [UCI MLR](https://archive.ics.uci.edu/dataset/352/online+retail) dhe vendose si `Online_Retail.xlsx` në të njëjtën dosje me kodin.

### 4.2 Nisja me një komandë (Linux / macOS)

```bash
bash run.sh
```

Skripti krijon virtual environment, instalon varësitë, inicializon SQLite, dhe nis të dy shërbimet.

### 4.3 Nisja hap pas hapi (Windows ose për debug)

```bash
# 1. Virtual environment
python -m venv .venv
source .venv/bin/activate           # Linux/macOS
# .venv\Scripts\activate            # Windows

# 2. Varësitë
pip install -r requirements.txt

# 3. Inicializim i bazës (vetëm hera e parë)
python ingest.py Online_Retail.xlsx

# 4. Nis FastAPI (terminal 1)
uvicorn main:app --reload --port 8000

# 5. Nis Dashboard-in (terminal 2)
python app.py
```

Hap në browser: **http://127.0.0.1:8050**

Dokumentimi automatik i API-së: **http://127.0.0.1:8000/docs**

---

## 5. Riprodhueshmëria

| Parametër | Vlera | Përse |
|-----------|-------|-------|
| `random_state` | 42 | Centroid-et fillestare të K-means të riprodhueshme |
| `n_init` | 10 | Zvogëlon rrezikun e minimumeve lokale |
| `n_clusters (k)` | 4 | Zgjedhje për interpretueshmëri marketingu |
| Standardizim | `StandardScaler` | Shkalla R/F/M ndryshon dramatikisht |

**Pas xhirimit të ingest.py, numrat duhet të jenë:**

- Klientë unikë: **4,338**
- Transaksione valide: **397,884**
- Të ardhura totale: **£8,911,408**
- Champions: 1,309 · Loyal: 876 · Potential: 972 · At Risk: 1,181
- PV1: 709 dakord · 159 false positives nga rregulli · 600 premtues vetëm RFM

Nëse numrat ndryshojnë, kontrollo versionin e scikit-learn (algoritmi K-means ka pasur ndryshime minore midis versioneve).

---

## 6. Endpoints e API-së

| Metoda | Path | Përshkrimi |
|--------|------|------------|
| GET | `/api/health` | Status i API-së dhe bazës |
| GET | `/api/kpi` | KPI agregate (kartat e dashboard-it) |
| GET | `/api/segments` | Shpërndarja e segmenteve |
| GET | `/api/customers` | Lista e klientëve (filtra: segment, top, sort_by) |
| GET | `/api/customer/{id}` | Profili i një klienti me historikun |
| GET | `/api/pareto` | Kurba Pareto e të ardhurave |
| GET | `/api/monthly-revenue` | Të ardhurat mujore |
| GET | `/api/pv1` | Krahasimi RFM vs naive (PV1) |
| POST | `/api/recompute` | Rikalibrim me numër të ri klusterash |

---

## 7. Kufizimet (në përputhje me Kap. 5.2)

- Vlerësimi bazohet mbi një dataset publik britanik, jo mbi të dhëna reale shqiptare.
- Asnjë përdorues real nuk ka ndërvepruar me prototipin; perceptimet e përdorimit mbeten të patestuara.
- Krahasimi RFM-naive mat divergjencën, jo superioritetin absolut.
- SQLite zëvendësohet me PostgreSQL nëse dataset-i kalon disa qindra mijë rreshta.

Këto kufizime përcaktojnë saktësisht shtrirjen e validitetit dhe drejtimet e kërkimit të ardhshëm.

---

## 8. Licenca dhe citimi

**Licenca:** MIT (kodi). Dataset-i Online Retail i nënshtrohet kushteve të Kaggle/UCI.

**Citimi i tezës:**
> Bixhi, M. (2026). *Integrimi i Data Analytics në Sistemet CRM: Prototip RFM dhe vlerësim i bazuar në simulim për NVM-të shqiptare* [Master's thesis]. Tirana Business University College.

**Citimi i dataset-it:**
> Chen, D., Sain, S. L., & Guo, K. (2012). Data mining for the online retail industry: A case study of RFM model-based customer segmentation using data mining. *Journal of Database Marketing & Customer Strategy Management*, 19(3), 197–208.
