# DRM Analytics Platform

A reproducible Python pipeline for **Disaster Risk Management** analytical workflows,
demonstrating geospatial analysis, vulnerability mapping, composite risk scoring,
anticipatory action trigger design, and decision-support reporting.

Built with publicly available humanitarian datasets (HDX, GDACS, EM-DAT open access).

---

## Modules

| # | Module | Key output |
|---|--------|------------|
| 01 | Hazard exposure index | GeoJSON with flood/cyclone hazard scores per admin unit |
| 02 | Vulnerability index | Composite Social Vulnerability Index (SVI) choropleth |
| 03 | Composite risk scoring | Risk matrix (hazard × vulnerability) with prioritisation |
| 04 | Anticipatory action triggers | Threshold-based early warning table |
| 05 | Decision-support report | Streamlit dashboard + automated situation report |

---

## Setup

```powershell
# Windows PowerShell
python -m venv venv
venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run the full pipeline

```powershell
python main.py
```

## Run the dashboard only

```powershell
streamlit run 05_decision_support\situation_report.py
```

---

## Data sources

- **HDX** — Admin boundaries, population, IPC classifications
- **GDACS** — Global Disaster Alert and Coordination System event feed
- **EM-DAT** — Historical disaster events (open access export)
- **INFORM** — Risk Index component scores

All datasets are downloaded automatically by `utils/data_loader.py` on first run.
Raw files are excluded from version control (see `.gitignore`).

---

## Project structure

```
drm-analytics-platform/
├── 01_hazard_exposure/
├── 02_vulnerability/
├── 03_risk_analysis/
├── 04_anticipatory_action/
├── 05_decision_support/
├── utils/
├── data/
├── reports/
├── main.py
└── requirements.txt
```

---

## Author

Mariel Andrianavalondrahona  
MSc Mathematics — AIMS Ghana  
[github.com/valofils](https://github.com/valofils)
