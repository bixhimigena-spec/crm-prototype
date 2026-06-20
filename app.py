# -*- coding: utf-8 -*-
"""
app.py
------
Dashboard interaktiv Plotly Dash për prototipin CRM+RFM.

Përputhet me arkitekturën tre-shtresore të Kap. 3.3 (Plotly Dash si shtresë
prezantimi) dhe demonstron PV2: reduktim i hapave nga 6 në 2 për nxjerrjen
e një njohurie vendimmarrëse.

Konsumon FastAPI në http://127.0.0.1:8000

Nis: python app.py
Hap:  http://127.0.0.1:8050
"""

import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, html, dcc, dash_table, Input, Output


API_BASE = "http://127.0.0.1:8000/api"


# Ngjyrat semantike të segmenteve (në përputhje me figurat e tezës)
SEGMENT_COLORS = {
    "Champions": "#2E7D32",   # jeshile e errët = vlerë e lartë
    "Loyal": "#66BB6A",       # jeshile e lehtë
    "Potential": "#1565C0",   # blu = mundësi
    "At Risk": "#C62828",     # kuqe = rrezik
}


# ============================================================
# UTILITARE
# ============================================================

def api_get(endpoint: str, retries: int = 3, timeout: int = 30):
    """
    Thirrje GET ndaj FastAPI me retry dhe trajtim graceful të gabimeve.
    Timeout i lartë (30s) për thirrjet e para që mund të shkaktojnë
    ngarkim të cache-së në API.
    """
    last_error = None
    for attempt in range(retries):
        try:
            r = requests.get(f"{API_BASE}{endpoint}", timeout=timeout)
            r.raise_for_status()
            return r.json()
        except requests.exceptions.RequestException as e:
            last_error = e
            if attempt < retries - 1:
                import time
                time.sleep(0.5 * (attempt + 1))  # backoff
    return {"error": str(last_error)}


def kpi_card(titulli: str, vlera: str, ngjyra: str = "#1565C0"):
    """Kartë KPI në stil të dashboard-eve profesionale."""
    return html.Div([
        html.Div(vlera, style={
            "fontSize": "32px", "fontWeight": "700",
            "color": ngjyra, "marginBottom": "4px"
        }),
        html.Div(titulli, style={
            "fontSize": "13px", "color": "#555",
            "textTransform": "uppercase", "letterSpacing": "0.5px"
        }),
    ], style={
        "backgroundColor": "#FFFFFF",
        "padding": "20px 24px",
        "borderRadius": "8px",
        "border": "1px solid #E0E0E0",
        "borderLeft": f"4px solid {ngjyra}",
        "boxShadow": "0 1px 3px rgba(0,0,0,0.05)",
        "flex": "1",
    })


# ============================================================
# DASH APP
# ============================================================

app = Dash(__name__, title="CRM+RFM Dashboard — Bixhi 2026")

app.layout = html.Div([
    # Header
    html.Div([
        html.Div([
            html.H1("CRM+RFM Dashboard",
                    style={"margin": 0, "color": "#1565C0",
                           "fontSize": "26px"}),
            html.Div("Prototip për tezën e diplomës MSh — Bixhi (2026), TBU",
                     style={"color": "#777", "fontSize": "13px",
                            "marginTop": "4px"}),
        ]),
        html.Div(id="health-status",
                 style={"color": "#2E7D32", "fontSize": "13px"}),
    ], style={
        "display": "flex", "justifyContent": "space-between",
        "alignItems": "center", "padding": "20px 28px",
        "borderBottom": "2px solid #1565C0", "backgroundColor": "#FFFFFF",
    }),

    # Filtra (sipas Kap 3.3.3: filtrim dinamik = HAPI 1 i workflow-it të 2 hapave)
    html.Div([
        html.Label("Segmenti:",
                   style={"fontWeight": "600", "marginRight": "8px"}),
        dcc.Dropdown(
            id="segment-filter",
            options=[
                {"label": "Të gjithë segmentet", "value": "all"},
                {"label": "Champions", "value": "Champions"},
                {"label": "Loyal", "value": "Loyal"},
                {"label": "Potential", "value": "Potential"},
                {"label": "At Risk", "value": "At Risk"},
            ],
            value="all",
            clearable=False,
            style={"width": "260px"},
        ),
        html.Div(id="filter-info",
                 style={"marginLeft": "20px", "color": "#555",
                        "fontSize": "13px", "alignSelf": "center"}),
    ], style={
        "display": "flex", "padding": "16px 28px",
        "backgroundColor": "#F8FAFC",
        "borderBottom": "1px solid #E0E0E0",
    }),

    # KPI cards
    html.Div(id="kpi-cards", style={
        "display": "flex", "gap": "16px",
        "padding": "20px 28px",
    }),

    # Grafikët kryesorë (rresht 1)
    html.Div([
        html.Div([
            html.H3("Shpërndarja e segmenteve",
                    style={"fontSize": "15px", "color": "#333"}),
            dcc.Graph(id="segment-pie", config={"displayModeBar": False}),
        ], style={"flex": "1", "padding": "16px",
                  "backgroundColor": "white",
                  "borderRadius": "8px",
                  "border": "1px solid #E0E0E0"}),

        html.Div([
            html.H3("Të ardhurat sipas segmentit (£)",
                    style={"fontSize": "15px", "color": "#333"}),
            dcc.Graph(id="segment-revenue", config={"displayModeBar": False}),
        ], style={"flex": "1", "padding": "16px",
                  "backgroundColor": "white",
                  "borderRadius": "8px",
                  "border": "1px solid #E0E0E0"}),
    ], style={"display": "flex", "gap": "16px", "padding": "0 28px"}),

    # Grafikët kryesorë (rresht 2)
    html.Div([
        html.Div([
            html.H3("Përqendrimi i të ardhurave (kurba Pareto)",
                    style={"fontSize": "15px", "color": "#333"}),
            dcc.Graph(id="pareto-chart", config={"displayModeBar": False}),
        ], style={"flex": "1", "padding": "16px",
                  "backgroundColor": "white",
                  "borderRadius": "8px",
                  "border": "1px solid #E0E0E0"}),

        html.Div([
            html.H3("Të ardhurat mujore",
                    style={"fontSize": "15px", "color": "#333"}),
            dcc.Graph(id="monthly-chart", config={"displayModeBar": False}),
        ], style={"flex": "1", "padding": "16px",
                  "backgroundColor": "white",
                  "borderRadius": "8px",
                  "border": "1px solid #E0E0E0"}),
    ], style={"display": "flex", "gap": "16px",
              "padding": "20px 28px 0 28px"}),

    # Tabela e klientëve (HAPI 2 i workflow-it: ekzekutim direkt veprimi)
    html.Div([
        html.H3(id="customer-table-title",
                style={"fontSize": "15px", "color": "#333",
                       "padding": "16px 16px 0 16px", "margin": 0}),
        html.Div("Renditja sipas vlerës monetare (Top 50).",
                 style={"padding": "0 16px 12px 16px",
                        "color": "#777", "fontSize": "12px"}),
        html.Div(id="customer-table-container",
                 style={"padding": "0 16px 16px 16px"}),
    ], style={
        "margin": "20px 28px",
        "backgroundColor": "white",
        "borderRadius": "8px",
        "border": "1px solid #E0E0E0",
    }),

    # Footer me PV1
    html.Div(id="pv1-panel", style={
        "margin": "20px 28px 40px 28px",
        "padding": "16px 20px",
        "backgroundColor": "#FFF8E1",
        "borderLeft": "4px solid #F9A825",
        "borderRadius": "4px",
        "fontSize": "13px",
    }),

    dcc.Interval(id="health-interval", interval=15_000, n_intervals=0),

], style={
    "fontFamily": "Arial, Helvetica, sans-serif",
    "backgroundColor": "#F4F6F8",
    "minHeight": "100vh",
})


# ============================================================
# CALLBACKS
# ============================================================

@app.callback(Output("health-status", "children"),
          Input("health-interval", "n_intervals"))
def update_health(_):
    h = api_get("/health")
    if "error" in h:
        return html.Span(f"⚠ API i palidhur: {h['error'][:40]}",
                         style={"color": "#C62828"})
    if not h.get("database_initialized"):
        return html.Span("⚠ Baza nuk është e inicializuar — xhiro ingest.py",
                         style={"color": "#C62828"})
    return html.Span(f"● API i lidhur  •  v{h.get('version', '?')}",
                     style={"color": "#2E7D32"})


@app.callback(Output("kpi-cards", "children"),
          Input("segment-filter", "value"))
def update_kpis(_segment):
    """KPI cards reflektojnë gjithmonë totalin e bazës (jo filtrin)."""
    k = api_get("/kpi")
    if "error" in k:
        return [html.Div("API i palidhur.",
                         style={"color": "#C62828", "padding": "20px"})]
    return [
        kpi_card("Të ardhura totale", f"£{k['total_revenue']:,.0f}", "#1565C0"),
        kpi_card("Klientë", f"{k['n_customers']:,}", "#2E7D32"),
        kpi_card("Vlera mes. e porosisë", f"£{k['avg_order_value']:,.0f}",
                 "#6A1B9A"),
        kpi_card("Norma e përsëritjes", f"{k['repeat_rate_pct']}%", "#EF6C00"),
    ]


@app.callback(Output("segment-pie", "figure"),
          Output("segment-revenue", "figure"),
          Input("segment-filter", "value"))
def update_segment_charts(_segment):
    segs = api_get("/segments")
    if isinstance(segs, dict) and "error" in segs:
        empty = go.Figure().add_annotation(
            text="API i palidhur", showarrow=False)
        return empty, empty

    df = pd.DataFrame(segs)
    colors = [SEGMENT_COLORS.get(s, "#777") for s in df["segment"]]

    pie = go.Figure(go.Pie(
        labels=df["segment"], values=df["n_customers"],
        marker_colors=colors, hole=0.45,
        textinfo="label+percent", textfont_size=12,
    ))
    pie.update_layout(margin=dict(t=20, l=10, r=10, b=10),
                      showlegend=False, height=320)

    bar = go.Figure(go.Bar(
        x=df["segment"], y=df["total_revenue"],
        marker_color=colors,
        text=[f"£{v:,.0f}" for v in df["total_revenue"]],
        textposition="outside",
    ))
    bar.update_layout(margin=dict(t=20, l=40, r=10, b=40),
                      yaxis_title="£", height=320,
                      yaxis=dict(tickformat=","))
    return pie, bar


@app.callback(Output("pareto-chart", "figure"),
          Input("segment-filter", "value"))
def update_pareto(_segment):
    p = api_get("/pareto")
    if "error" in p:
        return go.Figure()
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=p["customer_pct"], y=p["cumulative_revenue_pct"],
        mode="lines", line=dict(color="#1565C0", width=2.5),
    ))
    fig.add_hline(y=80, line_dash="dash", line_color="#C62828",
                  annotation_text="80% e të ardhurave",
                  annotation_position="bottom right")
    fig.update_layout(
        xaxis_title="% e klientëve (renditur sipas vlerës)",
        yaxis_title="% kumulative e të ardhurave",
        margin=dict(t=20, l=50, r=20, b=50), height=320,
    )
    return fig


@app.callback(Output("monthly-chart", "figure"),
          Input("segment-filter", "value"))
def update_monthly(_segment):
    m = api_get("/monthly-revenue")
    if "error" in m:
        return go.Figure()
    fig = go.Figure(go.Scatter(
        x=m["months"], y=m["revenue"],
        mode="lines+markers",
        line=dict(color="#1565C0", width=2),
        marker=dict(size=8, color="#1565C0"),
    ))
    fig.update_layout(
        yaxis_title="£",
        margin=dict(t=20, l=50, r=20, b=50), height=320,
        yaxis=dict(tickformat=","),
    )
    return fig


@app.callback(Output("customer-table-container", "children"),
          Output("customer-table-title", "children"),
          Output("filter-info", "children"),
          Input("segment-filter", "value"))
def update_customer_table(segment):
    customers = api_get(f"/customers?segment={segment}&top=50")
    if isinstance(customers, dict) and "error" in customers:
        return html.Div("API i palidhur."), "Klientët", ""

    df = pd.DataFrame(customers)
    if df.empty:
        return html.Div("Asnjë klient.",
                        style={"padding": "20px",
                               "color": "#777"}), "Klientët", ""

    df["monetary"] = df["monetary"].round(2)

    titulli = (f"Klientët — segmenti '{segment}'"
               if segment != "all"
               else "Klientët — të gjitha segmentet")
    info = f"{len(df)} klientë të shfaqur."

    table = dash_table.DataTable(
        data=df.to_dict("records"),
        columns=[
            {"name": "Klient ID", "id": "CustomerID"},
            {"name": "Recency (ditë)", "id": "recency", "type": "numeric"},
            {"name": "Frequency", "id": "frequency", "type": "numeric"},
            {"name": "Monetary (£)", "id": "monetary", "type": "numeric",
             "format": {"specifier": ",.2f"}},
            {"name": "Segmenti", "id": "segment"},
            {"name": "RFM Score", "id": "RFM_score"},
        ],
        style_cell={
            "fontFamily": "Arial", "fontSize": "13px",
            "padding": "8px 10px", "textAlign": "left",
        },
        style_header={
            "backgroundColor": "#F4F6F8", "fontWeight": "600",
            "borderBottom": "2px solid #1565C0",
        },
        style_data_conditional=[
            {"if": {"filter_query": "{segment} = 'Champions'"},
             "backgroundColor": "#E8F5E9"},
            {"if": {"filter_query": "{segment} = 'At Risk'"},
             "backgroundColor": "#FFEBEE"},
        ],
        page_size=15,
        sort_action="native",
        export_format="csv",
    )
    return table, titulli, info


@app.callback(Output("pv1-panel", "children"),
          Input("segment-filter", "value"))
def update_pv1(_):
    pv1 = api_get("/pv1")
    if "error" in pv1:
        return ""
    return [
        html.Strong("Vlerësim i PV1 — RFM kundrejt rregullit me një kriter:  "),
        html.Span(
            f"{pv1['dakord']} klientë në dakord me të dyja qasjet  •  "
            f"{pv1['vetem_naive_false_positives']} klientë joaktivë do të "
            f"merrnin gabimisht përparësi nga rregulli  •  "
            f"{pv1['vetem_rfm_premtues']} klientë premtues "
            f"({pv1['perqindja_e_humbur_nga_naive']}% e bazës) do të humbnin "
            f"plotësisht pa dimensionin e recency-t dhe frekuencës."
        ),
    ]


if __name__ == "__main__":
    # Pa "reloader" për të shmangur konfliktet me FastAPI në të njëjtin terminal
    app.run(host="127.0.0.1", port=8050, debug=False)
