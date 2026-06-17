# Methodology Notes — DRM Analytics Platform

## Overview

This platform implements a multi-dimensional disaster risk scoring framework
aligned with the INFORM Risk Index methodology and the Sendai Framework for
Disaster Risk Reduction 2015–2030.

---

## 1. Hazard & Exposure Index

**Formula:**
```
Hazard Index = 0.60 × INFORM_hazard + 0.40 × GDACS_score
```

**GDACS component** aggregates historical Orange and Red alert events
(floods, cyclones, earthquakes) weighted by:
- Alert severity (Red = 2×, Orange = 1×)
- Affected population (log-transformed)
- Hazard-type weights: FL 40%, TC 35%, EQ 25%

**Output range:** 0–10 (normalised min-max)

**Classification:**

| Score | Class |
|-------|-------|
| 0–3   | Low |
| 3–5   | Moderate |
| 5–7   | High |
| 7–10  | Critical |

---

## 2. Social Vulnerability Index (SVI)

Three equal-weight dimensions (1/3 each):

| Dimension | Indicator | Source |
|-----------|-----------|--------|
| Socioeconomic status | Poverty rate (%) | National surveys / WB |
| Household composition | Rural population fraction (%) | WorldPop / census |
| Coping capacity | INFORM lack-of-coping score | INFORM 2024 |

All indicators normalised 0–10 before aggregation.
Computed at **admin-1 level** and aggregated to country level via
population-weighted mean for the composite risk calculation.

**Hotspot detection:** units flagged if SVI ≥ 7.0 (threshold) OR
SVI > mean + 1 SD (statistical outlier). Either condition sufficient.

---

## 3. Composite Risk Score

**Formula (geometric mean — INFORM-aligned):**
```
Risk = ( Hazard × SVI_weighted × Coping )^(1/3)
```

The geometric mean is intentional: **no single dimension can compensate
for a very low score in another.** A country with extreme hazard but strong
coping capacity will not rank as Critical.

---

## 4. Anticipatory Action Triggers

**Trigger score:**
```
Trigger = 0.45 × Hazard_norm + 0.35 × GDACS_alert + 0.20 × Population_pressure
```

**Country-specific thresholds:**
- High/Critical risk countries: threshold = 6.0
- Moderate/Low risk countries: threshold = 7.0

**Readiness states:**

| Score | State |
|-------|-------|
| < 3.0 | MONITOR |
| ≥ 3.0 | WATCH |
| ≥ 5.0 | STANDBY |
| ≥ threshold | ACTIVATE |

**7-day forecast:** synthetic mean-reverting random walk with positive
drift for high-risk countries. In production: replace with GFS/ECMWF
precipitation forecasts or RSMC cyclone track probability maps.

---

## 5. Resource Allocation Model

Allocation weight per country:
```
Alloc = composite_risk × risk_class_weight × aa_state_multiplier
```

| Risk class | Weight | AA state | Multiplier |
|------------|--------|----------|------------|
| Critical   | 1.00   | ACTIVATE | 1.50× |
| High       | 0.65   | STANDBY  | 1.20× |
| Moderate   | 0.30   | WATCH    | 1.05× |
| Low        | 0.10   | MONITOR  | 1.00× |

Weights are normalised to sum to 100% across all countries.

---

## 6. Data Sources & Limitations

| Dataset | Source | Limitation |
|---------|--------|------------|
| INFORM Risk Index | EC JRC / DRMKC | Annual update; country-level only |
| GDACS events | EC / UNOSAT API | 2023–2024 window; Orange/Red only |
| Population / poverty | Synthetic (platform demo) | Replace with HDX COD in production |
| Admin boundaries | OCHA HDX | Not included in demo (no shapefile download) |

**This platform uses synthetic population and poverty data for demonstration
purposes.** Production deployment requires validated HDX or WorldPop datasets.

---

## 7. Sendai Framework Alignment

| Platform module | Sendai Priority |
|-----------------|-----------------|
| Hazard index + vulnerability SVI | Priority 1 — Understanding disaster risk |
| Risk matrix + prioritisation | Priority 2 — Strengthening DRR governance |
| Anticipatory action triggers | Priority 3 — Investing in DRR for resilience |
| Decision-support dashboard | Priority 4 — Enhancing preparedness for response |
