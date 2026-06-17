"""
01_hazard_exposure/exposure_calc.py
Compute population exposure per hazard class.

Method:
  1. Join hazard index with admin-level population table.
  2. Aggregate exposed population by hazard class and country.
  3. Produce exposure summary and bar chart.
  4. Export to data/processed/exposure_summary.csv.
"""

from pathlib import Path

import pandas as pd

from utils.data_loader import load_population_table
from utils.viz_utils import bar_chart
from .hazard_index import build_hazard_index

PROCESSED = Path("data/processed")


def build_exposure_table() -> pd.DataFrame:
    """
    Join hazard index (country level) with population data (admin1 level).
    Returns a DataFrame with exposure class assigned to each admin unit.

    Columns: iso3, admin1_name, population, poverty_rate,
             hazard_index, hazard_class, exposed_population
    """
    print("\n[exposure_calc] Loading hazard index...")
    hazard = build_hazard_index()[["iso3", "hazard_index", "hazard_class"]]

    print("[exposure_calc] Loading population table...")
    pop = load_population_table()

    df = pop.merge(hazard, on="iso3", how="left")
    df["hazard_class"] = df["hazard_class"].fillna("Unknown")

    # Exposed population = total population for High/Critical units
    df["exposed_population"] = df.apply(
        lambda r: r["population"] if r["hazard_class"] in ("High", "Critical") else 0,
        axis=1,
    )

    out = PROCESSED / "exposure_summary.csv"
    df.to_csv(out, index=False)
    print(f"[exposure_calc] Saved: {out}  ({len(df)} admin units)")
    return df


def exposure_by_country(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate total and exposed population by country."""
    agg = (
        df.groupby(["iso3", "hazard_class"], observed=True)
        .agg(
            total_population=("population", "sum"),
            exposed_population=("exposed_population", "sum"),
            admin_units=("admin1_name", "count"),
        )
        .reset_index()
    )
    return agg


def run():
    df = build_exposure_table()
    agg = exposure_by_country(df)

    print("\n[exposure_calc] Exposure by country and hazard class:")
    print(agg.to_string(index=False))

    # Chart: exposed population by admin unit (High + Critical only)
    high_crit = df[df["hazard_class"].isin(["High", "Critical"])].copy()
    if not high_crit.empty:
        high_crit["label"] = high_crit["iso3"] + " — " + high_crit["admin1_name"]
        bar_chart(
            high_crit,
            value_col="population",
            label_col="label",
            title="Population in High / Critical Hazard Zones",
            output_name="exposure_bar.png",
            color="#C84B31",
            top_n=15,
        )

    total_exposed = df["exposed_population"].sum()
    print(f"\n[exposure_calc] Total exposed population (High/Critical): "
          f"{total_exposed:,.0f}")


if __name__ == "__main__":
    run()
