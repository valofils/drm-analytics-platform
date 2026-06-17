"""
03_risk_analysis/prioritization.py
Translate composite risk scores into an operational prioritisation table
for NDMA / humanitarian actor use.

Outputs:
  - Console table: country tier, recommended action, and key indicators.
  - data/processed/prioritization_table.csv
  - data/processed/prioritization_bar.png
"""

from pathlib import Path

import pandas as pd

from utils.data_loader import load_population_table
from utils.viz_utils import bar_chart

PROCESSED = Path("data/processed")

# Action framework aligned with Sendai Framework priorities
ACTION_MAP = {
    "Critical": (
        "Immediate multi-sector response | Activate NDMA emergency operations | "
        "Deploy surge capacity | Engage OCHA / cluster system"
    ),
    "High": (
        "Strengthen early warning systems | Pre-position contingency stocks | "
        "Update contingency plans | Coordinate with regional DRM bodies"
    ),
    "Moderate": (
        "Capacity-building programmes | Community-based DRR activities | "
        "Risk communication campaigns | Seasonal preparedness reviews"
    ),
    "Low": (
        "Baseline monitoring | Data collection for risk profiling | "
        "Integrate DRR into development planning"
    ),
}

TIER_ORDER = {"Critical": 1, "High": 2, "Moderate": 3, "Low": 4}


def build_prioritization_table() -> pd.DataFrame:
    """
    Join risk scores with population data and apply action framework.

    Returns
    -------
    DataFrame with columns:
        tier, iso3, country, composite_risk, risk_class,
        total_population, recommended_action
    """
    risk_path = PROCESSED / "risk_scores.csv"
    if not risk_path.exists():
        raise FileNotFoundError(
            "risk_scores.csv not found. Run 03_risk_analysis.risk_matrix first."
        )
    risk = pd.read_csv(risk_path)[
        ["iso3", "country", "composite_risk", "risk_class"]
    ]

    # Aggregate population to country level
    pop = (
        load_population_table()
        .groupby("iso3")["population"]
        .sum()
        .reset_index(name="total_population")
    )

    df = risk.merge(pop, on="iso3", how="left")
    df["total_population"] = df["total_population"].fillna(0).astype(int)
    df["recommended_action"] = df["risk_class"].map(ACTION_MAP)
    df["tier"] = df["risk_class"].map(TIER_ORDER)
    df = df.sort_values(["tier", "composite_risk"], ascending=[True, False])
    df = df.reset_index(drop=True)

    out = PROCESSED / "prioritization_table.csv"
    df.to_csv(out, index=False)
    print(f"[prioritization] Saved: {out}")
    return df


def run():
    print("\n[prioritization] Building prioritisation table...")
    df = build_prioritization_table()

    for tier_label in ["Critical", "High", "Moderate", "Low"]:
        subset = df[df["risk_class"] == tier_label]
        if subset.empty:
            continue
        print(f"\n  ── TIER {TIER_ORDER[tier_label]}: {tier_label.upper()} ──")
        for _, row in subset.iterrows():
            pop_str = f"{row['total_population']:,.0f}" if row["total_population"] else "N/A"
            print(f"  {row['iso3']:4s}  {row['country']:<28s}  "
                  f"Risk: {row['composite_risk']:4.1f}  Pop: {pop_str}")
        print(f"  Action: {ACTION_MAP[tier_label][:80]}...")

    bar_chart(
        df,
        value_col="composite_risk",
        label_col="country",
        title="Operational Prioritisation — Composite Risk Score",
        output_name="prioritization_bar.png",
        color="#A0210F",
        top_n=15,
    )


if __name__ == "__main__":
    run()
