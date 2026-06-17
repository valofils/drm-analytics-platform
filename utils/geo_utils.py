"""
utils/geo_utils.py
Shared geospatial helper functions: reprojection, clipping,
dissolving, spatial joins, and centroid extraction.
"""

import geopandas as gpd
import pandas as pd
from shapely.geometry import box
from pyproj import CRS


# Standard CRS used across the platform
WGS84 = "EPSG:4326"
MOLLWEIDE = "ESRI:54009"   # Equal-area for area calculations


def reproject(gdf: gpd.GeoDataFrame, target_crs: str = WGS84) -> gpd.GeoDataFrame:
    """Reproject a GeoDataFrame to target CRS."""
    if gdf.crs is None:
        raise ValueError("GeoDataFrame has no CRS defined. Set it before reprojecting.")
    if gdf.crs.to_string() == CRS(target_crs).to_string():
        return gdf
    return gdf.to_crs(target_crs)


def clip_to_bbox(
    gdf: gpd.GeoDataFrame,
    minx: float,
    miny: float,
    maxx: float,
    maxy: float,
) -> gpd.GeoDataFrame:
    """Clip a GeoDataFrame to a bounding box (in the GDF's own CRS)."""
    bbox_geom = box(minx, miny, maxx, maxy)
    return gdf[gdf.geometry.intersects(bbox_geom)].copy()


def dissolve_by(gdf: gpd.GeoDataFrame, by: str, agg: dict | None = None) -> gpd.GeoDataFrame:
    """
    Dissolve geometries by a field, optionally aggregating numeric columns.

    Parameters
    ----------
    gdf : GeoDataFrame
    by  : column name to dissolve on
    agg : dict of {column: aggregation_function}, e.g. {"population": "sum"}
    """
    if agg:
        return gdf.dissolve(by=by, aggfunc=agg).reset_index()
    return gdf.dissolve(by=by).reset_index()


def spatial_join(
    left: gpd.GeoDataFrame,
    right: gpd.GeoDataFrame,
    how: str = "left",
    predicate: str = "intersects",
) -> gpd.GeoDataFrame:
    """
    Spatial join with automatic CRS alignment.
    Right GDF is reprojected to match left if CRS differs.
    """
    if left.crs != right.crs:
        right = right.to_crs(left.crs)
    return gpd.sjoin(left, right, how=how, predicate=predicate)


def add_centroids(gdf: gpd.GeoDataFrame, crs_for_calc: str = MOLLWEIDE) -> gpd.GeoDataFrame:
    """
    Add centroid longitude and latitude columns.
    Computation is done in equal-area projection for accuracy,
    coordinates stored back in WGS84.
    """
    projected = gdf.to_crs(crs_for_calc)
    centroids_proj = projected.geometry.centroid
    centroids_wgs = centroids_proj.to_crs(WGS84)
    gdf = gdf.copy()
    gdf["centroid_lon"] = centroids_wgs.x
    gdf["centroid_lat"] = centroids_wgs.y
    return gdf


def compute_area_km2(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Add an area_km2 column using Mollweide equal-area projection."""
    projected = gdf.to_crs(MOLLWEIDE)
    gdf = gdf.copy()
    gdf["area_km2"] = projected.geometry.area / 1e6
    return gdf


def validate_geometries(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Drop null geometries and attempt to fix invalid ones with buffer(0).
    Returns cleaned GeoDataFrame.
    """
    gdf = gdf[~gdf.geometry.isna()].copy()
    invalid_mask = ~gdf.geometry.is_valid
    if invalid_mask.any():
        n = invalid_mask.sum()
        print(f"  [geo_utils] Fixing {n} invalid geometry/ies with buffer(0).")
        gdf.loc[invalid_mask, "geometry"] = gdf.loc[invalid_mask, "geometry"].buffer(0)
    return gdf


def load_shapefile(path: str, crs: str = WGS84) -> gpd.GeoDataFrame:
    """Load a shapefile or GeoJSON, validate, and reproject to target CRS."""
    gdf = gpd.read_file(path)
    gdf = validate_geometries(gdf)
    gdf = reproject(gdf, crs)
    print(f"  [geo_utils] Loaded {len(gdf)} features from {path}")
    return gdf
