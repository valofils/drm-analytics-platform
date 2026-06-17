"""
04_anticipatory_action/forecast_integration.py
Simulate forecast-based trigger evaluation over a 7-day lead time window.

In a production system this module would ingest:
  - GFS / ECMWF precipitation forecasts (via Open-Meteo or ECMWF API)
  - RSMC tropical cyclone track forecasts
  - USGS ShakeCast earthquake probability maps

Here we generate a synthetic 7-day forecast ensemble for each country
in the trigger table, apply daily threshold checks, and produce:
  - A lead-time alert table (which day the threshold is first breached)
  - data/processed/forecast_alerts.csv
  - data/processed/forecast_timeline.png (time-series chart)
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from .trigger_thresholds import build_trigger_table

PROCESSED  = Path("data/processed")
LEAD_DAYS  = 7
RNG        = np.random.default_rng(seed=42)   # reproducible synthetic forecasts

# Colour map for AA states in chart
STATE_COLORS = {
    "ACTIVATE": "#C0392B",
    "STANDBY":  "#E67E22",
    "WATCH":    "#F1C40F",
    "MONITOR":  "#2ECC71",
}


def _synthetic_forecast(
    base_score: float,
    n_days: int = LEAD_DAYS,
    volatility: float = 1.2,
) -> np.ndarray:
    """
    Simulate a n_days forecast trajectory starting from base_score.
    Uses a mean-reverting random walk with positive drift for high-risk countries.
    """
    drift = 0.15 if base_score >= 6.0 else -0.05
    scores = [base_score]
    for _ in range(n_days - 1):
        delta = drift + RNG.normal(0, volatility)
        new   = np.clip(scores[-1] + delta, 0, 10)
        scores.append(round(new, 2))
    return np.array(scores)


def build_forecast_alerts() -> pd.DataFrame:
    """
    Run synthetic 7-day forecast for each country and detect
    first day the trigger threshold is breached.

    Returns
    -------
    DataFrame with columns:
        iso3, country, threshold_used, aa_state,
        day_1 … day_7,
        first_breach_day, peak_score, forecast_state
    """
    triggers = build_trigger_table()

    rows = []
    for _, t in triggers.iterrows():
        forecast = _synthetic_forecast(t["trigger_score"])
        breach_days = np.where(forecast >= t["threshold_used"])[0]
        first_breach = int(breach_days[0]) + 1 if len(breach_days) else None

        row = {
            "iso3":            t["iso3"],
            "country":         t["country"],
            "threshold_used":  t["threshold_used"],
            "current_state":   t["aa_state"],
        }
        for d, val in enumerate(forecast, start=1):
            row[f"day_{d}"] = val

        row["first_breach_day"] = first_breach
        row["peak_score"]       = round(float(forecast.max()), 2)
        row["forecast_state"]   = (
            "BREACH EXPECTED" if first_breach else "BELOW THRESHOLD"
        )
        rows.append(row)

    df = pd.DataFrame(rows)
    df = df.sort_values("peak_score", ascending=False).reset_index(drop=True)

    out = PROCESSED / "forecast_alerts.csv"
    df.to_csv(out, index=False)
    print(f"[forecast_integration] Saved: {out}")
    return df


def plot_forecast_timeline(df: pd.DataFrame) -> None:
    """Line chart: 7-day forecast trajectory per country."""
    day_cols = [f"day_{d}" for d in range(1, LEAD_DAYS + 1)]
    days     = list(range(1, LEAD_DAYS + 1))

    fig, ax = plt.subplots(figsize=(10, 5))

    for _, row in df.iterrows():
        scores = [row[c] for c in day_cols]
        color  = STATE_COLORS.get(row["current_state"], "#888888")
        ax.plot(days, scores, marker="o", lw=1.8, color=color,
                label=row["country"], alpha=0.85)
        # Mark breach day
        if pd.notna(row["first_breach_day"]):
            bd = int(row["first_breach_day"])
            ax.axvline(bd, color=color, lw=0.6, ls=":", alpha=0.5)

    # Threshold reference lines
    for thr, lbl, ls in [(7.0, "Default threshold (7.0)", "--"),
                          (6.0, "High-risk threshold (6.0)", ":")]:
        ax.axhline(thr, color="grey", lw=0.8, ls=ls, alpha=0.6)
        ax.text(LEAD_DAYS + 0.05, thr, lbl, va="center",
                fontsize=8, color="grey")

    # Legend for states
    patches = [
        mpatches.Patch(color=c, label=s)
        for s, c in STATE_COLORS.items()
    ]
    ax.legend(handles=patches, title="Current AA state",
              fontsize=8, loc="upper left")

    ax.set_xlim(1, LEAD_DAYS + 1.5)
    ax.set_ylim(0, 10.5)
    ax.set_xticks(days)
    ax.set_xticklabels([f"Day {d}" for d in days], fontsize=9)
    ax.set_ylabel("Trigger Score (0-10)", fontsize=11)
    ax.set_title("7-Day Anticipatory Action Forecast — Trigger Score Trajectories",
                 fontsize=13, fontweight="bold", pad=12)
    ax.spines[["top", "right"]].set_visible(False)

    plt.tight_layout()
    out = PROCESSED / "forecast_timeline.png"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[forecast_integration] Chart saved: {out}")


def run():
    print("\n[forecast_integration] Running 7-day forecast simulation...")
    df = build_forecast_alerts()

    day_cols = [f"day_{d}" for d in range(1, LEAD_DAYS + 1)]
    print("\n  7-Day Forecast Trigger Scores:\n")
    print(f"  {'Country':<20} {'Threshold':>9}  "
          + "  ".join(f"D{d}" for d in range(1, LEAD_DAYS + 1))
          + "  Breach  Peak")
    print(f"  {'-'*20} {'-'*9}  " + "  ".join(["----"] * LEAD_DAYS)
          + "  ------  ----")
    for _, row in df.iterrows():
        scores_str = "  ".join(f"{row[c]:4.1f}" for c in day_cols)
        breach = str(row["first_breach_day"]) if row["first_breach_day"] else "None"
        print(f"  {row['country']:<20} {row['threshold_used']:>9.1f}  "
              f"{scores_str}  {breach:>6}  {row['peak_score']:4.1f}")

    plot_forecast_timeline(df)

    breaches = df[df["forecast_state"] == "BREACH EXPECTED"]
    print(f"\n  Countries forecast to breach threshold within {LEAD_DAYS} days: "
          f"{len(breaches)}")
    for _, row in breaches.iterrows():
        print(f"  → {row['country']} ({row['iso3']})  "
              f"Day {row['first_breach_day']}  peak={row['peak_score']}")


if __name__ == "__main__":
    run()
