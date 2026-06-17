"""
04_anticipatory_action/trigger_thresholds.py
Define and evaluate anticipatory action triggers for each country.

Anticipatory action (AA) is pre-agreed, pre-financed humanitarian action
taken when a forecast reaches a defined threshold — before a disaster strikes.

Trigger framework (aligned with IFRC / WFP AA protocols):
  - Each country has a trigger_level derived from its composite risk score.
  - Triggers are evaluated against three forecast indicators:
      1. hazard_index       — current hazard exposure score (0-10)
      2. gdacs_alert_score  — recent GDACS alert severity (0-10)
      3. population_density_score — relative population pressure (0-10)
  - A weighted trigger score is computed.
  - If trigger_score >= country threshold → AA is ACTIVATED.

Three readiness states:
  WATCH    — monitoring elevated; no action yet
  STANDBY  — pre-positioning assets; briefing response teams
  ACTIVATE — release pre-approved funding; deploy anticipatory action

Output: data/processed/trigger_status.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd

from utils.data_loader import load_gdacs, load_population_table

PROCESSED = Path("data/processed")

# Trigger score weights
W_HAZARD    = 0.45
W_GDACS     = 0.35
W_POPULATION = 0.20

# State thresholds (applied to trigger_score 0-10)
STATE_THRESHOLDS = {
    "ACTIVATE": 7.0,
    "STANDBY":  5.0,
    "WATCH":    3.0,
    "MONITOR":  0.0,
}


def _norm(series: pd.Series) -> pd.Series:
    s_min, s_max = series.min(), series.max()
    if s_max == s_min:
        return pd.Series(5.0, index=series.index)
    return (series - s_min) / (s_max - s_min) * 10


def _gdacs_country_scores(events: pd.DataFrame) -> pd.DataFrame:
    """Score each country by recent GDACS alert severity."""
    if events.empty:
        return pd.DataFrame(columns=["iso3", "gdacs_alert_score"])

    severity_map  = {"Red": 3.0, "Orange": 1.5}
    events        = events.copy()
    events["sev"] = events["alert_level"].map(severity_map).fillna(0.5)
    events["affected"] = pd.to_numeric(events["affected"], errors="coerce").fillna(0)

    agg = (
        events.groupby("iso3")
        .agg(
            total_severity=("sev", "sum"),
            total_affected=("affected", "sum"),
            n_events=("event_id", "count"),
        )
        .reset_index()
    )
    agg["raw"] = agg["total_severity"] * np.log1p(agg["total_affected"])
    agg["gdacs_alert_score"] = _norm(agg["raw"])
    return agg[["iso3", "gdacs_alert_score"]]


def _population_pressure(pop_table: pd.DataFrame) -> pd.DataFrame:
    """Score countries by total population (proxy for exposure scale)."""
    country_pop = (
        pop_table.groupby("iso3")["population"]
        .sum()
        .reset_index(name="total_pop")
    )
    country_pop["population_density_score"] = _norm(country_pop["total_pop"])
    return country_pop[["iso3", "population_density_score"]]


def _assign_state(score: float) -> str:
    for state, threshold in STATE_THRESHOLDS.items():
        if score >= threshold:
            return state
    return "MONITOR"


def build_trigger_table() -> pd.DataFrame:
    """
    Build the anticipatory action trigger status table.

    Returns
    -------
    DataFrame with columns:
        iso3, country, hazard_index, gdacs_alert_score,
        population_density_score, trigger_score, aa_state,
        threshold_used
    """
    risk_path = PROCESSED / "risk_scores.csv"
    if not risk_path.exists():
        raise FileNotFoundError(
            "risk_scores.csv not found. Run 03_risk_analysis.risk_matrix first."
        )

    risk    = pd.read_csv(risk_path)[["iso3", "country", "hazard_index", "composite_risk"]]
    events  = load_gdacs()
    pop     = load_population_table()

    gdacs_scores = _gdacs_country_scores(events)
    pop_scores   = _population_pressure(pop)

    df = risk.merge(gdacs_scores, on="iso3", how="left")
    df = df.merge(pop_scores,     on="iso3", how="left")
    df["gdacs_alert_score"]        = df["gdacs_alert_score"].fillna(0.0)
    df["population_density_score"] = df["population_density_score"].fillna(0.0)

    # Normalise hazard_index to 0-10 within this table
    df["hazard_norm"] = _norm(df["hazard_index"])

    df["trigger_score"] = (
        W_HAZARD     * df["hazard_norm"] +
        W_GDACS      * df["gdacs_alert_score"] +
        W_POPULATION * df["population_density_score"]
    ).round(2)

    # Country-specific threshold: lower threshold for high-risk countries
    # Critical/High risk countries activate at 6.0, others at 7.0
    df["threshold_used"] = df["composite_risk"].apply(
        lambda r: 6.0 if r >= 5.0 else 7.0
    )

    df["aa_state"] = df.apply(
        lambda row: _assign_state(row["trigger_score"]), axis=1
    )

    df = df.sort_values("trigger_score", ascending=False).reset_index(drop=True)

    keep = [
        "iso3", "country", "hazard_index", "gdacs_alert_score",
        "population_density_score", "trigger_score", "aa_state", "threshold_used",
    ]
    df = df[keep]

    out = PROCESSED / "trigger_status.csv"
    df.to_csv(out, index=False)
    print(f"[trigger_thresholds] Saved: {out}")
    return df


def run():
    print("\n[trigger_thresholds] Building AA trigger table...")
    df = build_trigger_table()

    print("\n  Anticipatory Action Trigger Status:\n")
    print(f"  {'ISO3':<6} {'Country':<28} {'Trigger':>7} {'State':<10} {'Threshold':>9}")
    print(f"  {'-'*6} {'-'*28} {'-'*7} {'-'*10} {'-'*9}")
    for _, row in df.iterrows():
        print(
            f"  {row['iso3']:<6} {row['country']:<28} "
            f"{row['trigger_score']:>7.2f} {row['aa_state']:<10} "
            f"{row['threshold_used']:>9.1f}"
        )

    activated = df[df["aa_state"] == "ACTIVATE"]
    standby   = df[df["aa_state"] == "STANDBY"]

    print(f"\n  ACTIVATED : {len(activated)} country/ies")
    print(f"  STANDBY   : {len(standby)} country/ies")
    if not activated.empty:
        print(f"\n  *** AA ACTIVATION ALERT ***")
        for _, row in activated.iterrows():
            print(f"  → {row['country']} ({row['iso3']})  "
                  f"trigger_score={row['trigger_score']}")


if __name__ == "__main__":
    run()
