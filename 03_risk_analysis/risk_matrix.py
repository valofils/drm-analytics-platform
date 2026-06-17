"""
03_risk_analysis/risk_matrix.py
Compute a composite risk score by combining hazard exposure and vulnerability.

Method (INFORM-aligned):
    Risk = f(Hazard, Vulnerability, Lack of Coping Capacity)

    composite_risk = (hazard_index^(1/3)) * (svi^(1/3)) * (coping^(1/3))

    The geometric mean formulation (cube root of the product) reflects the
    INFORM methodology: no single dimension can compensate for a very low
    score in another — all three must be high for risk to be high.

    Score is then rescaled to 0-10 for interpretability.

Input:
    data/processed/hazard_index.csv
    data/processed/vulnerability_index.csv  (aggregated to country level)
    INFORM lack_of_coping (from data_loader)

Output:
    data/processed/risk_scores.csv
    data/processed/risk_matrix.png
"""

from pathlib import Path

import numpy as np
import pandas as pd

from utils.data_loader import load_inform
from utils.viz_utils import risk_matrix_plot, bar_chart

PROCESSED = Path("data/processed")


def _load_hazard() -> pd.DataFrame:
    path = PROCESSED / "hazard_index.csv"
    if not path.exists():
        raise FileNotFoundError(
            "hazard_index.csv not found. Run 01_hazard_exposure.hazard_index first."
        )
    return pd.read_csv(path)[["iso3", "country", "hazard_index"]]


def _load_svi_country() -> pd.DataFrame:
    """Aggregate admin-1 SVI to country level (population-weighted mean)."""
    path = PROCESSED / "vulnerability_index.csv"
    if not path.exists():
        raise FileNotFoundError(
            "vulnerability_index.csv not found. Run 02_vulnerability.vulnerability_index first."
        )
    df = pd.read_csv(path)
    country_svi = (
        df.groupby("iso3")
        .apply(
            lambda g: np.average(g["svi"], weights=g["population"]),
            include_groups=False,
        )
        .reset_index(name="svi_weighted")
    )
    return country_svi


def _norm_010(series: pd.Series) -> pd.Series:
    s_min, s_max = series.min(), series.max()
    if s_max == s_min:
        return pd.Series(5.0, index=series.index)
    return (series - s_min) / (s_max - s_min) * 10


def build_risk_scores() -> pd.DataFrame:
    """
    Build country-level composite risk scores.

    Returns
    -------
    DataFrame with columns:
        iso3, country, hazard_index, svi_weighted, coping_score,
        composite_risk, risk_class
    """
    print("\n[risk_matrix] Loading inputs...")
    hazard  = _load_hazard()
    svi     = _load_svi_country()
    inform  = load_inform()[["iso3", "lack_of_coping"]]

    df = hazard.merge(svi,    on="iso3", how="left")
    df = df.merge(inform,     on="iso3", how="left")
    df = df.dropna(subset=["hazard_index", "svi_weighted", "lack_of_coping"])

    # Normalise coping to 0-10
    df["coping_score"] = _norm_010(df["lack_of_coping"])

    print("[risk_matrix] Computing composite risk (geometric mean)...")
    # Avoid zero inputs — floor at 0.01
    h = df["hazard_index"].clip(lower=0.01)
    v = df["svi_weighted"].clip(lower=0.01)
    c = df["coping_score"].clip(lower=0.01)

    raw_risk = (h * v * c) ** (1 / 3)
    df["composite_risk"] = _norm_010(raw_risk).round(2)

    # Classification
    bins   = [-np.inf, 3.0, 5.0, 7.0, np.inf]
    labels = ["Low", "Moderate", "High", "Critical"]
    df["risk_class"] = pd.cut(df["composite_risk"], bins=bins, labels=labels)

    df = df.sort_values("composite_risk", ascending=False).reset_index(drop=True)

    out = PROCESSED / "risk_scores.csv"
    df.to_csv(out, index=False)
    print(f"[risk_matrix] Saved: {out}  ({len(df)} countries)")
    return df


def run():
    df = build_risk_scores()

    print("\n  Composite risk scores — top 15:")
    print(
        df[["iso3", "country", "hazard_index", "svi_weighted",
            "composite_risk", "risk_class"]]
        .head(15)
        .to_string(index=False)
    )

    # Risk matrix scatter plot
    risk_matrix_plot(
        df,
        hazard_col="hazard_index",
        vulnerability_col="svi_weighted",
        label_col="iso3",
        output_name="risk_matrix.png",
    )

    # Bar chart of composite risk
    bar_chart(
        df,
        value_col="composite_risk",
        label_col="country",
        title="Composite Disaster Risk Score by Country",
        output_name="composite_risk_bar.png",
        color="#D44000",
        top_n=15,
    )


if __name__ == "__main__":
    run()
