"""
01_hazard_exposure/hazard_index.py
Compute a multi-hazard exposure index per country using INFORM and GDACS data.

Hazards covered:
  - Flood (FL)
  - Tropical Cyclone (TC)
  - Earthquake (EQ)

Method:
  1. Load INFORM hazard & exposure scores (country level).
  2. Load GDACS historical events; compute event frequency and
     affected-population scores per country and hazard type.
  3. Combine into a normalised Multi-Hazard Index (MHI, 0-10).
  4. Export to data/processed/hazard_index.csv.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from utils.data_loader import load_gdacs, load_inform

PROCESSED = Path("data/processed")
PROCESSED.mkdir(parents=True, exist_ok=True)

# Weight scheme: INFORM baseline + GDACS event evidence
W_INFORM   = 0.60
W_GDACS    = 0.40

# Hazard-type weights within GDACS component
HAZARD_WEIGHTS = {"FL": 0.40, "TC": 0.35, "EQ": 0.25}


def _normalise(series: pd.Series, out_min: float = 0.0, out_max: float = 10.0) -> pd.Series:
    """Min-max normalise a series to [out_min, out_max]."""
    s_min, s_max = series.min(), series.max()
    if s_max == s_min:
        return pd.Series(out_max / 2, index=series.index)
    return out_min + (series - s_min) / (s_max - s_min) * (out_max - out_min)


def _gdacs_scores(events: pd.DataFrame) -> pd.DataFrame:
    """
    Derive per-country GDACS hazard scores.

    Scoring logic:
      - frequency_score  : number of Orange/Red events, normalised 0-10
      - impact_score     : log(total affected + 1), normalised 0-10
      - hazard_score     : weighted average across FL, TC, EQ sub-scores
    """
    if events.empty:
        return pd.DataFrame(columns=["iso3", "gdacs_score"])

    events = events.copy()
    events["affected"] = pd.to_numeric(events["affected"], errors="coerce").fillna(0)

    # Alert severity multiplier
    events["severity"] = events["alert_level"].map({"Red": 2.0, "Orange": 1.0}).fillna(0.5)

    rows = []
    for iso3, grp in events.groupby("iso3"):
        sub_scores = []
        for htype, hw in HAZARD_WEIGHTS.items():
            h = grp[grp["event_type"] == htype]
            if h.empty:
                sub_scores.append(0.0)
                continue
            freq  = len(h) * h["severity"].mean()
            impact = np.log1p(h["affected"].sum())
            sub_scores.append(hw * (freq + impact))
        rows.append({"iso3": iso3, "gdacs_raw": sum(sub_scores)})

    df_g = pd.DataFrame(rows)
    df_g["gdacs_score"] = _normalise(df_g["gdacs_raw"])
    return df_g[["iso3", "gdacs_score"]]


def build_hazard_index() -> pd.DataFrame:
    """
    Build and return the Multi-Hazard Index table.

    Returns
    -------
    DataFrame with columns:
        iso3, country, inform_hazard, gdacs_score, hazard_index, hazard_class
    """
    print("\n[hazard_index] Loading source data...")
    inform = load_inform()[["iso3", "country", "hazard_exposure"]].copy()
    inform["inform_hazard"] = _normalise(inform["hazard_exposure"])

    events = load_gdacs()
    gdacs  = _gdacs_scores(events)

    print("[hazard_index] Computing Multi-Hazard Index...")
    df = inform.merge(gdacs, on="iso3", how="left")
    df["gdacs_score"] = df["gdacs_score"].fillna(0.0)

    df["hazard_index"] = (
        W_INFORM * df["inform_hazard"] +
        W_GDACS  * df["gdacs_score"]
    ).round(2)

    # Classification
    bins   = [-np.inf, 3.0, 5.0, 7.0, np.inf]
    labels = ["Low", "Moderate", "High", "Critical"]
    df["hazard_class"] = pd.cut(df["hazard_index"], bins=bins, labels=labels)

    df = df.sort_values("hazard_index", ascending=False).reset_index(drop=True)

    out = PROCESSED / "hazard_index.csv"
    df.to_csv(out, index=False)
    print(f"[hazard_index] Saved: {out}  ({len(df)} countries)")
    return df


def run():
    df = build_hazard_index()
    print("\n  Top 10 countries by Multi-Hazard Index:")
    print(
        df[["iso3", "country", "hazard_index", "hazard_class"]]
        .head(10)
        .to_string(index=False)
    )


if __name__ == "__main__":
    run()
