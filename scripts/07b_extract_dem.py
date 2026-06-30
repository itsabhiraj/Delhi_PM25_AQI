import rasterio
import geopandas as gpd
import pandas as pd
import numpy as np
from rasterstats import zonal_stats
import os

# ── Corrected Relative Paths ──────────────────────────────────────────────────
grid_path  = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\processed\vectors\Delhi_Grid_1km.shp"
elev_path  = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\raw\DEM\Elevation.tif"
slope_path = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\raw\DEM\Slope.tif"
output_dir = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\processed\tables"
os.makedirs(output_dir, exist_ok=True)

# ── Validation Checks ─────────────────────────────────────────────────────────
for file_p in [grid_path, elev_path, slope_path]:
    if not os.path.exists(file_p):
        print(f"❌ ERROR: Missing required file path at ➔ {file_p}")
        print("Please verify the file has finished downloading and is placed correctly.")
        exit()

# ── Load 1km Data Grid ────────────────────────────────────────────────────────
grid = gpd.read_file(grid_path)
print(f"Loaded Target Grid Cells: {len(grid)}")
print(f"Original Vector CRS     : {grid.crs}")

# ── Read Raster Metadata to Align Projections ──────────────────────────────────
with rasterio.open(elev_path) as src:
    raster_crs = src.crs
    print(f"Target Raster CRS       : {raster_crs}")

# Dynamically reproject vector grids to match the GeoTIFF coordinate system
if grid.crs != raster_crs:
    print("🔄 Reprojecting grid vector array to match raster coordinate frames...")
    grid_reprojected = grid.to_crs(raster_crs)
else:
    grid_reprojected = grid

# ── Zonal Statistics extraction ───────────────────────────────────────────────
print("\n🏔️ Extracting elevation metrics per 1km grid cell...")
elev_stats = zonal_stats(
    grid_reprojected,
    elev_path,
    stats       = ["mean", "min", "max"],
    nodata      = -9999,
    all_touched = True
)

print("📐 Extracting terrain slope steepness per 1km grid cell...")
slope_stats = zonal_stats(
    grid_reprojected,
    slope_path,
    stats       = ["mean"],
    nodata      = -9999,
    all_touched = True
)

# ── Build output matrix ───────────────────────────────────────────────────────
result = grid[["Grid_ID", "Lat", "Lon"]].copy()
result["Elevation_m"]    = [s["mean"] for s in elev_stats]
result["Elevation_min"]  = [s["min"]  for s in elev_stats]
result["Elevation_max"]  = [s["max"]  for s in elev_stats]
result["Slope_deg"]      = [s["mean"] for s in slope_stats]

# Clean up data points and handle border nan fragments safely
result = result.dropna(subset=["Elevation_m"])

# Round to standard topographic precisions
result["Elevation_m"]   = result["Elevation_m"].round(2)
result["Elevation_min"] = result["Elevation_min"].round(2)
result["Elevation_max"] = result["Elevation_max"].round(2)
result["Slope_deg"]      = result["Slope_deg"].round(4)

# ── Save Feature Matrix ───────────────────────────────────────────────────────
output_path = os.path.join(output_dir, "DEM_Delhi.csv")
result.to_csv(output_path, index=False)

print(f"\n✅ Topographic feature engineering complete!")
print(f"Grid cells successfully mapped : {len(result)}")
print(f"Mean Elevation over Delhi      : {result['Elevation_m'].mean():.1f} m")
print(f"Elevation Spectrum Range       : {result['Elevation_min'].min():.1f}m ➔ {result['Elevation_max'].max():.1f}m")
print(f"Mean Terrain Slope Angularity  : {result['Slope_deg'].mean():.2f} degrees")
print(f"\nSaved master topography matrix to: {output_path}")