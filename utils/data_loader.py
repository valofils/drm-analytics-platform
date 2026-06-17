"""
utils/data_loader.py
Data ingestion helpers for public humanitarian datasets:
  - HDX (Humanitarian Data Exchange) — admin boundaries, population
  - GDACS — Global Disaster Alert and Coordination System event feed
  - INFORM — Risk Index scores (CSV)
  - EM-DAT synthetic fallback — historical disaster statistics

All raw files are cached in data/raw/ and excluded from version control.
"""

import json
import os
import time
from pathlib import Path

import pandas as pd
import requests

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")

RAW_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Generic download helper
# ---------------------------------------------------------------------------

def download_file(url: str, dest: Path, timeout: int = 60) -> Path:
    """
    Download a file from url to dest if not already present.
    Returns the destination path.
    """
    if dest.exists():
        print(f"  [data_loader] Using cached: {dest.name}")
        return dest
    print(f"  [data_loader] Downloading: {url}")
    response = requests.get(url, timeout=timeout, stream=True)
    response.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    print(f"  [data_loader] Saved: {dest}")
    return dest


# ---------------------------------------------------------------------------
# INFORM Risk Index
# ---------------------------------------------------------------------------

INFORM_URL = (
    "https://drmkc.jrc.ec.europa.eu/inform-index/Portals/0/InfoRM/2024/"
    "INFORM_Risk_2024_v069.csv"
)


def load_inform(force_download: bool = False) -> pd.DataFrame:
    """
    Load INFORM Risk Index 2024.
    Falls back to synthetic data if download fails (offline environments).

    Returns DataFrame with columns:
        iso3, country, hazard_exposure, vulnerability, lack_of_coping,
        inform_risk
    """
    dest = RAW_DIR / "inform_risk_2024.csv"

    if not dest.exists() or force_download:
        try:
            download_file(INFORM_URL, dest)
        except Exception as exc:
            print(f"  [data_loader] INFORM download failed ({exc}). Using synthetic data.")
            return _synthetic_inform()

    try:
        df = pd.read_csv(dest, encoding="utf-8", skiprows=1)
        # Normalise column names — INFORM CSVs vary by year
        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
        keep = {
            "iso3": "iso3",
            "country": "country",
            "hazard_&_exposure": "hazard_exposure",
            "vulnerability": "vulnerability",
            "lack_of_coping_capacity": "lack_of_coping",
            "inform_risk": "inform_risk",
        }
        available = {k: v for k, v in keep.items() if k in df.columns}
        df = df[list(available.keys())].rename(columns=available)
        df = df.dropna(subset=["iso3"])
        print(f"  [data_loader] INFORM: {len(df)} countries loaded.")
        return df
    except Exception as exc:
        print(f"  [data_loader] INFORM parse error ({exc}). Using synthetic data.")
        return _synthetic_inform()


def _synthetic_inform() -> pd.DataFrame:
    """
    Synthetic INFORM-style dataset for 20 high-risk countries.
    Used when live download is unavailable.
    """
    records = [
        ("AFG", "Afghanistan",      9.1, 7.8, 8.2, 8.5),
        ("HTI", "Haiti",            7.4, 8.1, 8.6, 8.2),
        ("SOM", "Somalia",          6.8, 8.3, 9.0, 8.1),
        ("SSD", "South Sudan",      5.9, 8.5, 9.1, 7.9),
        ("SYR", "Syria",            7.2, 7.9, 8.4, 7.8),
        ("YEM", "Yemen",            6.5, 8.0, 8.8, 7.7),
        ("MDG", "Madagascar",       7.8, 6.9, 7.5, 7.4),
        ("MOZ", "Mozambique",       8.2, 6.7, 7.2, 7.3),
        ("BGD", "Bangladesh",       8.5, 6.4, 6.8, 7.2),
        ("MMR", "Myanmar",          7.0, 7.1, 7.6, 7.2),
        ("PAK", "Pakistan",         7.6, 6.6, 7.0, 7.1),
        ("ETH", "Ethiopia",         5.4, 7.4, 7.9, 7.0),
        ("NGA", "Nigeria",          5.8, 7.2, 7.5, 6.9),
        ("PHL", "Philippines",      8.8, 5.9, 6.2, 6.9),
        ("GTM", "Guatemala",        7.3, 6.3, 6.7, 6.8),
        ("COD", "DR Congo",         4.9, 7.6, 8.0, 6.8),
        ("NER", "Niger",            5.1, 7.8, 8.1, 6.7),
        ("MLI", "Mali",             5.6, 7.3, 7.8, 6.6),
        ("TCD", "Chad",             5.3, 7.5, 7.9, 6.5),
        ("CAF", "Central African Republic", 4.5, 7.9, 8.4, 6.4),
    ]
    df = pd.DataFrame(
        records,
        columns=["iso3", "country", "hazard_exposure",
                 "vulnerability", "lack_of_coping", "inform_risk"],
    )
    print(f"  [data_loader] Synthetic INFORM: {len(df)} records.")
    return df


# ---------------------------------------------------------------------------
# GDACS event feed
# ---------------------------------------------------------------------------

GDACS_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"

GDACS_PARAMS = {
    "eventtypes": "EQ,FL,TC",   # Earthquake, Flood, Tropical Cyclone
    "alertlevel": "Orange,Red",
    "fromdate": "2023-01-01",
    "todate": "2024-12-31",
    "pagesize": "50",
}


def load_gdacs(force_download: bool = False) -> pd.DataFrame:
    """
    Load recent GDACS alert events (Orange/Red level).
    Falls back to synthetic data if API is unreachable.

    Returns DataFrame with columns:
        event_id, event_type, alert_level, country, iso3,
        date, latitude, longitude, affected
    """
    dest = RAW_DIR / "gdacs_events.json"

    if not dest.exists() or force_download:
        try:
            print(f"  [data_loader] Querying GDACS API...")
            resp = requests.get(GDACS_URL, params=GDACS_PARAMS, timeout=30)
            resp.raise_for_status()
            with open(dest, "w") as f:
                json.dump(resp.json(), f)
            print(f"  [data_loader] GDACS events saved.")
        except Exception as exc:
            print(f"  [data_loader] GDACS API failed ({exc}). Using synthetic data.")
            return _synthetic_gdacs()

    try:
        with open(dest) as f:
            raw = json.load(f)
        features = raw.get("features", [])
        rows = []
        for feat in features:
            p = feat.get("properties", {})
            g = feat.get("geometry", {})
            coords = g.get("coordinates", [None, None])
            rows.append({
                "event_id":    p.get("eventid"),
                "event_type":  p.get("eventtype"),
                "alert_level": p.get("alertlevel"),
                "country":     p.get("country"),
                "iso3":        p.get("iso3"),
                "date":        p.get("fromdate"),
                "longitude":   coords[0],
                "latitude":    coords[1],
                "affected":    p.get("affectedpopulation", 0),
            })
        df = pd.DataFrame(rows)
        print(f"  [data_loader] GDACS: {len(df)} events loaded.")
        return df
    except Exception as exc:
        print(f"  [data_loader] GDACS parse error ({exc}). Using synthetic data.")
        return _synthetic_gdacs()


def _synthetic_gdacs() -> pd.DataFrame:
    """Synthetic GDACS-style event records."""
    records = [
        ("FL-2023-001", "FL", "Red",    "Bangladesh",  "BGD", "2023-06-15", 23.7,  90.4,  450000),
        ("TC-2023-012", "TC", "Red",    "Mozambique",  "MOZ", "2023-02-22", -19.8, 35.3,  180000),
        ("EQ-2023-044", "EQ", "Orange", "Afghanistan", "AFG", "2023-10-07",  37.5, 62.9,   95000),
        ("FL-2023-089", "FL", "Orange", "Pakistan",    "PAK", "2023-08-11",  29.4, 70.5,  320000),
        ("TC-2024-003", "TC", "Red",    "Philippines", "PHL", "2024-01-30",  14.1, 121.9, 240000),
        ("FL-2024-021", "FL", "Red",    "Madagascar",  "MDG", "2024-03-05", -18.9, 47.5,   87000),
        ("EQ-2024-055", "EQ", "Orange", "Haiti",       "HTI", "2024-05-18",  18.5, -72.3,  61000),
        ("FL-2024-062", "FL", "Orange", "Nigeria",     "NGA", "2024-07-02",   9.1,   8.7, 135000),
    ]
    df = pd.DataFrame(
        records,
        columns=["event_id", "event_type", "alert_level", "country",
                 "iso3", "date", "latitude", "longitude", "affected"],
    )
    print(f"  [data_loader] Synthetic GDACS: {len(df)} records.")
    return df


# ---------------------------------------------------------------------------
# Population data (synthetic admin-level)
# ---------------------------------------------------------------------------

def load_population_table() -> pd.DataFrame:
    """
    Returns a synthetic admin-level population table.
    In production, replace with HDX WorldPop or OCHA COD population data.

    Columns: iso3, admin1_name, population, urban_pct, poverty_rate
    """
    records = [
        ("MDG", "Analamanga",         3_600_000, 72, 42),
        ("MDG", "Atsinanana",         1_200_000, 18, 77),
        ("MDG", "Boeny",                720_000, 34, 69),
        ("MDG", "Diana",                680_000, 31, 65),
        ("MDG", "Atsimo-Andrefana",     950_000, 15, 82),
        ("MDG", "Sofia",                980_000, 12, 81),
        ("MDG", "Haute Matsiatra",    1_100_000, 20, 74),
        ("MOZ", "Maputo",             1_800_000, 85, 38),
        ("MOZ", "Nampula",            5_200_000, 22, 63),
        ("MOZ", "Zambezia",           4_700_000, 14, 71),
        ("BGD", "Dhaka",             21_000_000, 92, 22),
        ("BGD", "Sylhet",             3_800_000, 30, 48),
        ("BGD", "Khulna",             2_300_000, 37, 52),
        ("PHL", "Metro Manila",       13_900_000, 98, 18),
        ("PHL", "Central Luzon",      12_400_000, 55, 31),
        ("PHL", "Leyte",               2_200_000, 29, 57),
    ]
    df = pd.DataFrame(
        records,
        columns=["iso3", "admin1_name", "population", "urban_pct", "poverty_rate"],
    )
    return df
