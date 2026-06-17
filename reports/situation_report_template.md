# Disaster Risk Situation Report
**Platform:** DRM Analytics Platform · iMMAP  
**Reporting period:** {{ reporting_period }}  
**Generated:** {{ generation_date }}  
**Prepared by:** {{ author }}

---

## 1. Executive Summary

{{ executive_summary }}

**Key alerts:**
- Countries with Critical risk: {{ n_critical }}
- Anticipatory Action activated: {{ n_activated }}
- Population in vulnerability hotspots: {{ pop_at_risk }}

---

## 2. Risk Overview

| Country | Hazard Index | SVI | Composite Risk | Class |
|---------|-------------|-----|----------------|-------|
{{ risk_table_rows }}

---

## 3. Vulnerability Hotspots

{{ n_hotspots }} admin-1 units identified as vulnerability hotspots.

| Rank | Admin Unit | Country | SVI | Population |
|------|------------|---------|-----|------------|
{{ hotspot_table_rows }}

**Total population at risk:** {{ pop_at_risk }}

---

## 4. Anticipatory Action Status

| Country | Trigger Score | State | Threshold |
|---------|--------------|-------|-----------|
{{ trigger_table_rows }}

### Countries requiring immediate action

{{ aa_narrative }}

---

## 5. 7-Day Forecast

{{ forecast_narrative }}

---

## 6. Recommended Actions

### Tier 1 — Critical (immediate response)
{{ tier1_actions }}

### Tier 2 — High (preparedness)
{{ tier2_actions }}

### Tier 3 — Moderate (capacity building)
{{ tier3_actions }}

---

## 7. Resource Allocation Recommendations

| Country | Risk Score | AA State | Allocation |
|---------|-----------|----------|------------|
{{ allocation_table_rows }}

---

## 8. Methodology

See `reports/methodology_notes.md` for full documentation of scoring
frameworks, data sources, and Sendai Framework alignment.

---

*This report was generated automatically by the DRM Analytics Platform.
All scores are based on publicly available humanitarian datasets.
Figures should be validated against ground-truth operational data
before informing resource deployment decisions.*
