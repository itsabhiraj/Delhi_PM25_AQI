import pandas as pd
import geopandas as gpd
import numpy as np
import os
import warnings
from shapely.errors import ShapelyDeprecationWarning

# Suppress minor spatial warnings for clean console output
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=ShapelyDeprecationWarning)

# ── Absolute Path Routing ─────────────────────────────────────────────────────
base_dir   = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI"
tables_dir = os.path.join(base_dir, "data", "processed", "tables")
vector_dir = os.path.join(base_dir, "data", "processed", "vectors")
output_dir = os.path.join(base_dir, "data", "final")

os.makedirs(output_dir, exist_ok=True)

# ── Load all processed tables ─────────────────────────────────────────────────
print("Loading all processed tables...")

cpcb  = pd.read_csv(os.path.join(tables_dir, "PM25_Delhi_Clean.csv"),          parse_dates=["Date"])
aod   = pd.read_csv(os.path.join(tables_dir, "AOD_Delhi_Clean.csv"),       parse_dates=["Date"])
s5p   = pd.read_csv(os.path.join(tables_dir, "S5P_Pollutants.csv"),            parse_dates=["Date"])
era5  = pd.read_csv(os.path.join(tables_dir, "ERA5_Weather_Clean.csv"),        parse_dates=["Date"])
dem   = pd.read_csv(os.path.join(tables_dir, "DEM_Delhi.csv"))
lulc  = pd.read_csv(os.path.join(tables_dir, "LULC_Delhi.csv"))
roads = pd.read_csv(os.path.join(tables_dir, "Road_Density_Delhi.csv"))
pop   = pd.read_csv(os.path.join(tables_dir, "Population_Density_Delhi.csv"))
grid  = gpd.read_file(os.path.join(vector_dir, "Delhi_Grid_1km.shp"))

print(f"  CPCB records     : {len(cpcb):,}")
print(f"  AOD records      : {len(aod):,}")
print(f"  S5P records      : {len(s5p):,}")
print(f"  ERA5 records     : {len(era5):,}")
print(f"  DEM cells        : {len(dem):,}")
print(f"  LULC cells       : {len(lulc):,}")
print(f"  Road cells       : {len(roads):,}")
print(f"  Population cells : {len(pop):,}")

# ── Step 1: Average AOD to daily if multiple observations per day ─────────────
aod = aod.groupby("Date")["AOD"].mean().reset_index()
print(f"\nAOD after daily averaging: {len(aod)} days")

# ── Step 2: Snap each CPCB station to nearest grid cell ──────────────────────
print("\nSnapping CPCB stations to 1km grid cells...")

# Convert CPCB stations to GeoDataFrame
cpcb_gdf = gpd.GeoDataFrame(
    cpcb,
    geometry = gpd.points_from_xy(cpcb["Lon"], cpcb["Lat"]),
    crs      = "EPSG:4326"
).to_crs(epsg=32643)

# Spatial join — assign each station reading to its grid cell
grid_proj = grid[["Grid_ID", "geometry"]].copy()
cpcb_joined = gpd.sjoin_nearest(
    cpcb_gdf,
    grid_proj,
    how            = "left",
    max_distance   = 2000,    # max 2km snap distance
    distance_col   = "snap_dist_m"
)

print(f"  Stations snapped : {cpcb_joined['Station'].nunique()}")
print(f"  Records snapped  : {len(cpcb_joined):,}")

# ── Step 3: Aggregate multiple stations per grid cell per day ─────────────────
print("\nAggregating multiple stations per grid cell per day...")

daily_grid = (
    cpcb_joined.groupby(["Date", "Grid_ID"])
    .agg(
        PM25         = ("PM25", "mean"),
        PM25_std     = ("PM25", "std"),
        Station_Count= ("Station", "nunique")
    )
    .reset_index()
)

print(f"  Grid-day records : {len(daily_grid):,}")

# ── Step 4: Merge time-varying satellite and met data ────────────────────────
print("\nMerging time-varying data on Date...")

time_data = (
    daily_grid
    .merge(aod,  on="Date", how="left")
    .merge(s5p,  on="Date", how="left")
    .merge(era5, on="Date", how="left")
)

print(f"  Records after time merge : {len(time_data):,}")

# ── Step 5: Merge static spatial layers on Grid_ID ───────────────────────────
print("\nMerging static spatial layers on Grid_ID...")

# Prepare static layers — keep only needed columns
dem_cols  = ["Grid_ID", "Elevation_m", "Slope_deg"]
lulc_cols = ["Grid_ID", "Pct_Built_up", "Pct_Vegetation",
             "Pct_Cropland", "Pct_Water", "Pct_Tree_cover"]
road_cols = ["Grid_ID", "Road_Density", "Road_Length_m"]
pop_cols  = ["Grid_ID", "Pop_Total", "Pop_Density_km2"]

# Filter to available columns only
dem_cols  = [c for c in dem_cols  if c in dem.columns]
lulc_cols = [c for c in lulc_cols if c in lulc.columns]
road_cols = [c for c in road_cols if c in roads.columns]
pop_cols  = [c for c in pop_cols  if c in pop.columns]

master = (
    time_data
    .merge(dem[dem_cols],     on="Grid_ID", how="left")
    .merge(lulc[lulc_cols],   on="Grid_ID", how="left")
    .merge(roads[road_cols],  on="Grid_ID", how="left")
    .merge(pop[pop_cols],     on="Grid_ID", how="left")
)

# ── Step 6: Add grid centroid coordinates ────────────────────────────────────
grid_coords = grid[["Grid_ID"]].copy()
# Best practice: calculate centroid in projected space, then convert to WGS84 lat/lon
grid_coords_wgs84 = grid.geometry.centroid.to_crs(epsg=4326)
grid_coords["Lat"] = grid_coords_wgs84.y
grid_coords["Lon"] = grid_coords_wgs84.x

master = master.merge(grid_coords, on="Grid_ID", how="left")

# ── Step 7: Add temporal features ────────────────────────────────────────────
print("\nEngineering temporal features...")

master["Year"]        = master["Date"].dt.year
master["Month"]       = master["Date"].dt.month
master["DOY"]         = master["Date"].dt.dayofyear
master["Season"]      = master["Month"].map({
    12: "Winter", 1: "Winter",  2: "Winter",
    3:  "Spring", 4: "Spring",  5: "Spring",
    6:  "Monsoon",7: "Monsoon", 8: "Monsoon", 9: "Monsoon",
    10: "PostMon",11: "PostMon"
})

# ── Step 8: Final column ordering ────────────────────────────────────────────
final_cols = [
    # Identity
    "Date", "Grid_ID", "Lat", "Lon",
    # Temporal
    "Year", "Month", "DOY", "Season",
    # Satellite
    "AOD", "NO2", "SO2", "CO", "AER_AI",
    # Meteorology
    "Temp_C", "RH", "Wind_Speed_ms", "Wind_Dir_deg",
    "Rainfall_mm", "Pressure_hPa",
    # Terrain
    "Elevation_m", "Slope_deg",
    # Land use
    "Pct_Built_up", "Pct_Vegetation", "Pct_Cropland",
    "Pct_Water", "Pct_Tree_cover",
    # Infrastructure
    "Road_Density", "Road_Length_m",
    # Population
    "Pop_Total", "Pop_Density_km2",
    # Target variable
    "PM25", "PM25_std", "Station_Count",
]

# Keep only columns that exist
final_cols = [c for c in final_cols if c in master.columns]
master     = master[final_cols]

# ── Step 9: Sort ──────────────────────────────────────────────────────────────
master = master.sort_values(["Date", "Grid_ID"]).reset_index(drop=True)

# ── Step 10: Save ─────────────────────────────────────────────────────────────
output_path = os.path.join(output_dir, "Master_PM25_Dataset.csv")
master.to_csv(output_path, index=False)

# ── Final report ──────────────────────────────────────────────────────────────
print(f"\n{'='*55}")
print(f"MASTER DATASET ASSEMBLY COMPLETE")
print(f"{'='*55}")
print(f"Total rows           : {len(master):,}")
print(f"Total columns        : {len(master.columns)}")
print(f"Date range           : {master['Date'].min().date()} → {master['Date'].max().date()}")
print(f"Unique grid cells    : {master['Grid_ID'].nunique()}")
print(f"Unique dates         : {master['Date'].nunique()}")
print(f"\nPM2.5 statistics:")
print(f"  Mean               : {master['PM25'].mean():.1f} µg/m³")
print(f"  Median             : {master['PM25'].median():.1f} µg/m³")
print(f"  Max                : {master['PM25'].max():.1f} µg/m³")
print(f"  Missing            : {master['PM25'].isna().sum():,}")
print(f"\nMissing value summary:")
missing_counts = master.isna().sum()
print(missing_counts[missing_counts > 0])
print(f"\nSaved to: {output_path}")