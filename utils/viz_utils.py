"""
utils/viz_utils.py
Shared visualisation helpers:
  - Choropleth maps (Folium)
  - Risk matrix heatmap (matplotlib)
  - Bar and scatter charts (matplotlib / seaborn)
  - HTML map export
"""

from pathlib import Path

import folium
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
import pandas as pd
import seaborn as sns

OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# iMMAP-aligned colour palette
CMAP_RISK    = "YlOrRd"
CMAP_VUL     = "PuBu"
CMAP_HAZARD  = "Blues"


# ---------------------------------------------------------------------------
# Folium choropleth
# ---------------------------------------------------------------------------

def choropleth_map(
    gdf: gpd.GeoDataFrame,
    value_col: str,
    key_col: str,
    title: str,
    cmap: str = CMAP_RISK,
    output_name: str = "map.html",
    tooltip_cols: list[str] | None = None,
) -> folium.Map:
    """
    Generate a Folium choropleth map and save as HTML.

    Parameters
    ----------
    gdf         : GeoDataFrame with geometry and value_col
    value_col   : column to map (numeric)
    key_col     : unique ID column (e.g. iso3, admin1_pcode)
    title       : map title shown as overlay
    cmap        : matplotlib colormap name
    output_name : filename for saved HTML
    tooltip_cols: list of columns to show in tooltip
    """
    # Centre map on data centroid
    bounds = gdf.total_bounds  # minx, miny, maxx, maxy
    center = [(bounds[1] + bounds[3]) / 2, (bounds[0] + bounds[2]) / 2]

    m = folium.Map(location=center, zoom_start=4, tiles="CartoDB positron")

    folium.Choropleth(
        geo_data=gdf.__geo_interface__,
        data=gdf[[key_col, value_col]],
        columns=[key_col, value_col],
        key_on=f"feature.properties.{key_col}",
        fill_color=cmap,
        fill_opacity=0.75,
        line_opacity=0.4,
        legend_name=value_col.replace("_", " ").title(),
        nan_fill_color="lightgrey",
    ).add_to(m)

    # Tooltip
    if tooltip_cols:
        folium.GeoJson(
            gdf,
            tooltip=folium.GeoJsonTooltip(fields=tooltip_cols),
            style_function=lambda x: {"fillOpacity": 0, "weight": 0},
        ).add_to(m)

    # Title
    title_html = f"""
    <div style="position:fixed;top:10px;left:50%;transform:translateX(-50%);
    z-index:1000;background:white;padding:6px 16px;border-radius:4px;
    font-family:Arial;font-size:14px;font-weight:bold;box-shadow:2px 2px 6px rgba(0,0,0,0.3)">
    {title}
    </div>"""
    m.get_root().html.add_child(folium.Element(title_html))

    out_path = OUTPUT_DIR / output_name
    m.save(str(out_path))
    print(f"  [viz_utils] Map saved: {out_path}")
    return m


# ---------------------------------------------------------------------------
# Risk matrix heatmap
# ---------------------------------------------------------------------------

def risk_matrix_plot(
    df: pd.DataFrame,
    hazard_col: str,
    vulnerability_col: str,
    label_col: str,
    output_name: str = "risk_matrix.png",
) -> None:
    """
    Scatter-style risk matrix: hazard on X, vulnerability on Y,
    quadrant shading (low / medium / high / critical).
    """
    fig, ax = plt.subplots(figsize=(9, 7))

    # Quadrant background shading
    ax.axhspan(0, 5,  xmin=0,   xmax=0.5, alpha=0.08, color="green",  label="_nolegend_")
    ax.axhspan(5, 10, xmin=0,   xmax=0.5, alpha=0.08, color="yellow", label="_nolegend_")
    ax.axhspan(0, 5,  xmin=0.5, xmax=1.0, alpha=0.08, color="orange", label="_nolegend_")
    ax.axhspan(5, 10, xmin=0.5, xmax=1.0, alpha=0.12, color="red",    label="_nolegend_")

    # Quadrant labels
    for txt, x, y in [
        ("Low",      2.5, 2.5), ("Moderate", 2.5, 7.5),
        ("High",     7.5, 2.5), ("Critical", 7.5, 7.5),
    ]:
        ax.text(x, y, txt, ha="center", va="center",
                fontsize=11, color="grey", alpha=0.5, fontstyle="italic")

    # Points
    sc = ax.scatter(
        df[hazard_col], df[vulnerability_col],
        c=df[hazard_col] * df[vulnerability_col],
        cmap=CMAP_RISK, s=120, edgecolors="white", linewidths=0.8,
        zorder=3,
    )
    plt.colorbar(sc, ax=ax, label="Composite risk score")

    # Labels
    for _, row in df.iterrows():
        ax.annotate(
            row[label_col],
            xy=(row[hazard_col], row[vulnerability_col]),
            xytext=(5, 5), textcoords="offset points",
            fontsize=8, color="#333333",
        )

    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.set_xlabel("Hazard & Exposure Score", fontsize=12)
    ax.set_ylabel("Vulnerability Score", fontsize=12)
    ax.set_title("Disaster Risk Matrix", fontsize=14, fontweight="bold", pad=14)
    ax.axvline(5, color="grey", lw=0.6, ls="--", alpha=0.5)
    ax.axhline(5, color="grey", lw=0.6, ls="--", alpha=0.5)

    plt.tight_layout()
    out_path = OUTPUT_DIR / output_name
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [viz_utils] Risk matrix saved: {out_path}")


# ---------------------------------------------------------------------------
# Horizontal bar chart
# ---------------------------------------------------------------------------

def bar_chart(
    df: pd.DataFrame,
    value_col: str,
    label_col: str,
    title: str,
    output_name: str = "bar_chart.png",
    color: str = "#E05C2E",
    top_n: int = 15,
) -> None:
    """Horizontal bar chart of top_n rows sorted by value_col."""
    df_plot = df.nlargest(top_n, value_col).sort_values(value_col)

    fig, ax = plt.subplots(figsize=(8, max(4, len(df_plot) * 0.45)))
    bars = ax.barh(df_plot[label_col], df_plot[value_col], color=color, edgecolor="white")
    ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=8)
    ax.set_xlabel(value_col.replace("_", " ").title(), fontsize=11)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.spines[["top", "right"]].set_visible(False)

    plt.tight_layout()
    out_path = OUTPUT_DIR / output_name
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [viz_utils] Bar chart saved: {out_path}")


# ---------------------------------------------------------------------------
# Time-series line plot
# ---------------------------------------------------------------------------

def event_timeline(
    df: pd.DataFrame,
    date_col: str,
    value_col: str,
    group_col: str | None = None,
    title: str = "Event timeline",
    output_name: str = "timeline.png",
) -> None:
    """Line chart of values over time, optionally grouped."""
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col])

    fig, ax = plt.subplots(figsize=(10, 4))
    if group_col:
        for grp, sub in df.groupby(group_col):
            sub = sub.sort_values(date_col)
            ax.plot(sub[date_col], sub[value_col], marker="o", label=grp, lw=1.5)
        ax.legend(fontsize=9)
    else:
        df_s = df.sort_values(date_col)
        ax.plot(df_s[date_col], df_s[value_col], marker="o", color="#185FA5", lw=1.5)

    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Date", fontsize=11)
    ax.set_ylabel(value_col.replace("_", " ").title(), fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.autofmt_xdate()

    plt.tight_layout()
    out_path = OUTPUT_DIR / output_name
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  [viz_utils] Timeline saved: {out_path}")
