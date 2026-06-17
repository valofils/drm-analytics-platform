"""
05_decision_support/situation_report.py
Streamlit decision-support dashboard for NDMA / humanitarian coordinators.

Panels:
  1. Executive summary  — key metrics and AA alerts
  2. Risk overview      — composite risk scores and classification table
  3. Vulnerability      — SVI hotspot table and bar chart
  4. Hazard exposure    — hazard index table
  5. Anticipatory action— trigger status and 7-day forecast
  6. Methodology        — transparent documentation of the scoring framework

Run:
    streamlit run 05_decision_support/situation_report.py
"""

from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

PROCESSED = Path("data/processed")

st.set_page_config(
    page_title="DRM Analytics Platform",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    path = PROCESSED / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def load_image(name: str):
    path = PROCESSED / name
    if not path.exists():
        return None
    return Image.open(path)


def state_badge(state: str) -> str:
    colours = {
        "ACTIVATE": "🔴",
        "STANDBY":  "🟠",
        "WATCH":    "🟡",
        "MONITOR":  "🟢",
    }
    return f"{colours.get(state, '⚪')} {state}"


def risk_badge(cls: str) -> str:
    colours = {
        "Critical": "🔴",
        "High":     "🟠",
        "Moderate": "🟡",
        "Low":      "🟢",
    }
    return f"{colours.get(cls, '⚪')} {cls}"


# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------

risk        = load_csv("risk_scores.csv")
hazard      = load_csv("hazard_index.csv")
vulnerability = load_csv("vulnerability_index.csv")
hotspots    = load_csv("vulnerability_hotspots.csv")
triggers    = load_csv("trigger_status.csv")
forecast    = load_csv("forecast_alerts.csv")
priority    = load_csv("prioritization_table.csv")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

st.sidebar.image(
    "https://www.immap.org/wp-content/uploads/2020/01/iMMAP-logo.png",
    width=160,
)
st.sidebar.title("DRM Analytics Platform")
st.sidebar.caption("Disaster Risk Management · Decision Support")

panel = st.sidebar.radio(
    "Navigation",
    [
        "Executive Summary",
        "Risk Overview",
        "Vulnerability",
        "Hazard Exposure",
        "Anticipatory Action",
        "Methodology",
    ],
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Data sources: INFORM Risk Index · GDACS · EM-DAT  \n"
    "Framework: Sendai DRR · IFRC AA Protocol"
)

# ---------------------------------------------------------------------------
# Panel 1 — Executive Summary
# ---------------------------------------------------------------------------

if panel == "Executive Summary":
    st.title("🌍 DRM Analytics Platform — Executive Summary")
    st.caption("iMMAP Information Management · Disaster Risk Management Portfolio")

    # Key metrics
    if not risk.empty:
        n_critical = (risk["risk_class"] == "Critical").sum()
        n_high     = (risk["risk_class"] == "High").sum()
        top_risk   = risk.iloc[0]["country"] if len(risk) else "—"
    else:
        n_critical, n_high, top_risk = 0, 0, "—"

    if not triggers.empty:
        n_activated = (triggers["aa_state"] == "ACTIVATE").sum()
        n_standby   = (triggers["aa_state"] == "STANDBY").sum()
    else:
        n_activated, n_standby = 0, 0

    if not hotspots.empty:
        pop_at_risk = hotspots[hotspots["is_hotspot"] == True]["population"].sum()
    else:
        pop_at_risk = 0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Critical risk countries", n_critical)
    col2.metric("High risk countries",     n_high)
    col3.metric("AA activations",          n_activated, delta="Action required" if n_activated else None, delta_color="inverse")
    col4.metric("AA standby",              n_standby)
    col5.metric("Population in hotspots",  f"{pop_at_risk:,.0f}")

    st.markdown("---")

    # AA alert banner
    if not triggers.empty:
        activated = triggers[triggers["aa_state"] == "ACTIVATE"]
        if not activated.empty:
            st.error(
                f"⚠️ **ANTICIPATORY ACTION ACTIVATED** — "
                + ", ".join(
                    f"{r['country']} (score {r['trigger_score']:.1f})"
                    for _, r in activated.iterrows()
                )
            )

    # Prioritisation table
    st.subheader("Operational Prioritisation")
    if not priority.empty:
        display = priority[["iso3", "country", "composite_risk", "risk_class", "total_population"]].copy()
        display["risk_class"] = display["risk_class"].apply(risk_badge)
        display["total_population"] = display["total_population"].apply(lambda x: f"{x:,.0f}")
        display.columns = ["ISO3", "Country", "Risk Score", "Risk Class", "Population"]
        st.dataframe(display, use_container_width=True, hide_index=True)
    else:
        st.info("Run the full pipeline first: `python main.py`")

    # Charts
    col_a, col_b = st.columns(2)
    with col_a:
        img = load_image("risk_matrix.png")
        if img:
            st.image(img, caption="Risk Matrix — Hazard × Vulnerability", use_column_width=True)
    with col_b:
        img = load_image("composite_risk_bar.png")
        if img:
            st.image(img, caption="Composite Risk Score by Country", use_column_width=True)

# ---------------------------------------------------------------------------
# Panel 2 — Risk Overview
# ---------------------------------------------------------------------------

elif panel == "Risk Overview":
    st.title("📊 Composite Risk Scores")

    if not risk.empty:
        st.subheader("Country Risk Table")
        display = risk[["iso3", "country", "hazard_index", "svi_weighted",
                         "composite_risk", "risk_class"]].copy()
        display["risk_class"] = display["risk_class"].apply(risk_badge)
        display.columns = ["ISO3", "Country", "Hazard Index",
                            "SVI (weighted)", "Composite Risk", "Class"]
        st.dataframe(display, use_container_width=True, hide_index=True)

        col_a, col_b = st.columns(2)
        with col_a:
            img = load_image("risk_matrix.png")
            if img:
                st.image(img, use_column_width=True)
        with col_b:
            img = load_image("composite_risk_bar.png")
            if img:
                st.image(img, use_column_width=True)
    else:
        st.info("No risk data found. Run `python -m 03_risk_analysis.risk_matrix`.")

# ---------------------------------------------------------------------------
# Panel 3 — Vulnerability
# ---------------------------------------------------------------------------

elif panel == "Vulnerability":
    st.title("🏘️ Social Vulnerability Index (SVI)")

    if not hotspots.empty:
        hotspot_units = hotspots[hotspots["is_hotspot"] == True].copy()

        st.subheader(f"Hotspot Units  ({len(hotspot_units)} identified)")
        display = hotspot_units[[
            "iso3", "admin1_name", "population", "svi", "svi_class", "hotspot_rank"
        ]].copy()
        display["svi_class"] = display["svi_class"].apply(risk_badge)
        display["population"] = display["population"].apply(lambda x: f"{x:,.0f}")
        display.columns = ["ISO3", "Admin-1", "Population", "SVI", "Class", "Rank"]
        st.dataframe(display, use_container_width=True, hide_index=True)

        col_a, col_b = st.columns(2)
        with col_a:
            img = load_image("hotspot_bar.png")
            if img:
                st.image(img, caption="Vulnerability Hotspots", use_column_width=True)
        with col_b:
            img = load_image("vulnerability_bar.png")
            if img:
                st.image(img, caption="Full SVI — All Admin Units", use_column_width=True)

        st.subheader("All Admin Units")
        all_units = vulnerability.copy() if not vulnerability.empty else hotspots.copy()
        if "svi_class" in all_units.columns:
            all_units["svi_class"] = all_units["svi_class"].apply(risk_badge)
        st.dataframe(all_units, use_container_width=True, hide_index=True)
    else:
        st.info("No vulnerability data. Run `python -m 02_vulnerability.hotspot_detection`.")

# ---------------------------------------------------------------------------
# Panel 4 — Hazard Exposure
# ---------------------------------------------------------------------------

elif panel == "Hazard Exposure":
    st.title("⚡ Multi-Hazard Exposure Index")

    if not hazard.empty:
        st.subheader("Hazard Index — All Countries")
        display = hazard[["iso3", "country", "hazard_index", "hazard_class"]].copy()
        display["hazard_class"] = display["hazard_class"].apply(risk_badge)
        display.columns = ["ISO3", "Country", "Hazard Index", "Class"]
        st.dataframe(display, use_container_width=True, hide_index=True)

        st.subheader("Hazards covered")
        st.markdown(
            "| Hazard | Source | Weight |\n"
            "|--------|--------|--------|\n"
            "| Flood (FL) | GDACS + INFORM | 40% |\n"
            "| Tropical Cyclone (TC) | GDACS + INFORM | 35% |\n"
            "| Earthquake (EQ) | GDACS + INFORM | 25% |\n"
        )
    else:
        st.info("No hazard data. Run `python -m 01_hazard_exposure.hazard_index`.")

# ---------------------------------------------------------------------------
# Panel 5 — Anticipatory Action
# ---------------------------------------------------------------------------

elif panel == "Anticipatory Action":
    st.title("🚨 Anticipatory Action Triggers")

    if not triggers.empty:
        st.subheader("Current Trigger Status")
        display = triggers.copy()
        display["aa_state"] = display["aa_state"].apply(state_badge)
        display["trigger_score"] = display["trigger_score"].round(2)
        display.columns = [c.replace("_", " ").title() for c in display.columns]
        st.dataframe(display, use_container_width=True, hide_index=True)

    if not forecast.empty:
        st.subheader("7-Day Forecast — Trigger Score Trajectories")
        img = load_image("forecast_timeline.png")
        if img:
            st.image(img, use_column_width=True)

        st.subheader("Forecast Detail Table")
        day_cols = [f"day_{d}" for d in range(1, 8)]
        show_cols = ["country", "threshold_used", "current_state",
                     "first_breach_day", "peak_score"] + day_cols
        available = [c for c in show_cols if c in forecast.columns]
        display = forecast[available].copy()
        display["current_state"] = display["current_state"].apply(state_badge)
        st.dataframe(display, use_container_width=True, hide_index=True)

        breaches = forecast[forecast["forecast_state"] == "BREACH EXPECTED"]
        if not breaches.empty:
            st.warning(
                f"⚠️ {len(breaches)} country/ies forecast to breach threshold "
                f"within 7 days: "
                + ", ".join(
                    f"{r['country']} (Day {int(r['first_breach_day'])})"
                    for _, r in breaches.iterrows()
                )
            )
    else:
        st.info("No forecast data. Run `python -m 04_anticipatory_action.forecast_integration`.")

# ---------------------------------------------------------------------------
# Panel 6 — Methodology
# ---------------------------------------------------------------------------

elif panel == "Methodology":
    st.title("📖 Methodology")
    st.markdown("""
### Composite Risk Formula

Risk is computed using a **geometric mean** formulation aligned with the
[INFORM Risk Index](https://drmkc.jrc.ec.europa.eu/inform-index) methodology:

```
Composite Risk = ( Hazard × Vulnerability × Coping Capacity )^(1/3)
```

All three dimensions are scored 0–10. The geometric mean ensures that
**no single dimension compensates for a very low score in another** — a country
must present elevated hazard, vulnerability, and low coping capacity to rank
as Critical.

---

### Multi-Hazard Index

| Component | Source | Weight |
|-----------|--------|--------|
| INFORM hazard & exposure score | INFORM Risk 2024 | 60% |
| GDACS event frequency & severity | GDACS API (Orange + Red alerts) | 40% |

Hazard types: Flood (FL, 40%), Tropical Cyclone (TC, 35%), Earthquake (EQ, 25%).

---

### Social Vulnerability Index (SVI)

| Dimension | Indicator | Direction |
|-----------|-----------|-----------|
| Socioeconomic status | Poverty rate | Higher → more vulnerable |
| Household composition | Rural fraction | Higher → more vulnerable |
| Coping capacity | INFORM lack-of-coping score | Higher → more vulnerable |

Each dimension receives equal weight (1/3).

---

### Anticipatory Action Triggers

Trigger score is a weighted composite:

| Indicator | Weight |
|-----------|--------|
| Hazard index | 45% |
| GDACS alert severity | 35% |
| Population pressure | 20% |

**Thresholds:**
- High/Critical risk countries → threshold = 6.0
- Moderate/Low risk countries → threshold = 7.0

**States:** MONITOR → WATCH (≥3.0) → STANDBY (≥5.0) → ACTIVATE (≥threshold)

---

### Data Sources

| Dataset | Provider | Access |
|---------|----------|--------|
| INFORM Risk Index | EC JRC / DRMKC | Public CSV |
| GDACS Events | EC / UNOSAT | Public API |
| Admin boundaries | OCHA / HDX | Public GeoJSON |
| Population | WorldPop / OCHA COD | Public |

---

### Alignment with Sendai Framework

This platform operationalises **Sendai Framework Priority 1** (understanding
disaster risk) and **Priority 2** (strengthening disaster risk governance)
through evidence-based risk profiling, hotspot identification, and
pre-agreed anticipatory action protocols.
    """)

# ---------------------------------------------------------------------------

def run():
    """Entry point for main.py pipeline runner (non-interactive)."""
    print("[situation_report] Streamlit dashboard module loaded.")
    print("  To launch: streamlit run 05_decision_support/situation_report.py")
