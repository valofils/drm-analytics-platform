"""
05_decision_support/resource_allocation.py
Generate a resource allocation recommendation table for DRM coordinators.

Logic:
  - Combines composite risk, population at risk, and AA trigger state.
  - Applies a simple scoring model to recommend budget allocation weights.
  - Outputs a printable allocation table and data/processed/resource_allocation.csv.
"""

from pathlib import Path

import pandas as pd
import numpy as np

PROCESSED = Path("data/processed")

# Allocation weights by risk class and AA state
RISK_WEIGHT = {"Critical": 1.0, "High": 0.65, "Moderate": 0.30, "Low": 0.10}
AA_MULTIPLIER = {"ACTIVATE": 1.50, "STANDBY": 1.20, "WATCH": 1.05, "MONITOR": 1.00}

RESPONSE_CATEGORIES = {
    "Critical": ["Emergency Operations", "Surge Deployment",
                 "Cluster Coordination", "Anticipatory Cash Transfer"],
    "High":     ["Early Warning Systems", "Contingency Stock Pre-positioning",
                 "Capacity Building", "Community Preparedness"],
    "Moderate": ["Risk Communication", "DRR Training",
                 "Seasonal Preparedness", "Data Collection"],
    "Low":      ["Baseline Monitoring", "DRR Mainstreaming"],
}


def build_allocation_table() -> pd.DataFrame:
    risk_path     = PROCESSED / "risk_scores.csv"
    trigger_path  = PROCESSED / "trigger_status.csv"
    priority_path = PROCESSED / "prioritization_table.csv"

    for p in [risk_path, trigger_path, priority_path]:
        if not p.exists():
            raise FileNotFoundError(f"{p.name} not found. Run the full pipeline first.")

    risk     = pd.read_csv(risk_path)[["iso3", "composite_risk", "risk_class"]]
    triggers = pd.read_csv(trigger_path)[["iso3", "aa_state"]]
    priority = pd.read_csv(priority_path)[["iso3", "country", "total_population"]]

    df = priority.merge(risk,     on="iso3", how="left")
    df = df.merge(triggers,       on="iso3", how="left")
    df["aa_state"]  = df["aa_state"].fillna("MONITOR")
    df["risk_class"] = df["risk_class"].fillna("Low")

    # Allocation score
    df["risk_weight"] = df["risk_class"].map(RISK_WEIGHT).fillna(0.10)
    df["aa_mult"]     = df["aa_state"].map(AA_MULTIPLIER).fillna(1.0)
    df["alloc_score"] = (df["composite_risk"] * df["risk_weight"] * df["aa_mult"]).round(3)

    # Normalise to allocation percentage
    total = df["alloc_score"].sum()
    df["allocation_pct"] = ((df["alloc_score"] / total) * 100).round(1)

    df["recommended_activities"] = df["risk_class"].map(
        lambda c: " | ".join(RESPONSE_CATEGORIES.get(c, []))
    )

    df = df.sort_values("alloc_score", ascending=False).reset_index(drop=True)

    out = PROCESSED / "resource_allocation.csv"
    df.to_csv(out, index=False)
    print(f"[resource_allocation] Saved: {out}")
    return df


def run():
    print("\n[resource_allocation] Computing allocation recommendations...")
    df = build_allocation_table()

    print(f"\n  {'Country':<28} {'Risk':>6}  {'AA State':<10} {'Alloc %':>7}  Activities")
    print(f"  {'-'*28} {'-'*6}  {'-'*10} {'-'*7}  {'-'*40}")
    for _, row in df.iterrows():
        activities = " | ".join(
            RESPONSE_CATEGORIES.get(row["risk_class"], [])[:2]
        ) + ("..." if len(RESPONSE_CATEGORIES.get(row["risk_class"], [])) > 2 else "")
        print(
            f"  {row['country']:<28} {row['composite_risk']:>6.1f}  "
            f"{row['aa_state']:<10} {row['allocation_pct']:>6.1f}%  {activities}"
        )

    print(f"\n  Total allocation: 100%  across {len(df)} countries")


if __name__ == "__main__":
    run()
