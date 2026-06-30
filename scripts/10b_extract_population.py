import rasterio
import geopandas as gpd
import pandas as pd
import numpy as np
from rasterstats import zonal_stats
import os

# ── Production Path Routing ───────────────────────────────────────────────────
grid_path  = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\processed\vectors\Delhi_Grid_1km.shp"
pop_path   = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\raw\Population_Density.tif"
output_dir = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\processed\tables"
output_file = os.path.join(output_dir, "Population_Density_Delhi.csv")

os.makedirs(output_dir, exist_ok=True)

if not os.path.exists(pop_path):
    print(f"❌ Error: Could not locate your downloaded file at {pop_path}")
    print("Please download 'Population_Density.tif' from your Google Drive before continuing.")
    exit()

print("📖 Ingesting spatial components...")
grid = gpd.read_file(grid_path)
print(f"  Grid Mesh Loaded: {len(grid)} target squares.")

# Profile the input metadata parameters
with rasterio.open(pop_path) as src:
    print(f"📊 Population GeoTIFF CRS : {src.crs}")
    print(f"📊 Population resolution : {src.res}")
    print(f"📊 Raster Nodata Definition: {src.nodata}")

print("\n🧮 Executing zonal statistic aggregations across cells...")
# Calculate pixel value statistics inside every 1km polygon bounds
pop_stats = zonal_stats(
    grid,
    pop_path,
    stats       = ["sum", "mean", "max"],
    nodata      = -99999 if src.nodata is None else src.nodata,
    all_touched = True
)

# ── Assemble Output Dataset Matrix ───────────────────────────────────────────
result = grid[["Grid_ID", "Lat", "Lon"]].copy()

# Map raw statistics into structural output arrays
result["Pop_Total"]       = [s["sum"] if s["sum"] is not None else 0.0 for s in pop_stats]
result["Pop_Density_km2"] = result["Pop_Total"]  # Since the cell footprint is exactly 1 km²
result["Pop_Mean_100m"]   = [s["mean"] if s["mean"] is not None else 0.0 for s in pop_stats]
result["Pop_Max_100m"]    = [s["max"] if s["max"] is not None else 0.0 for s in pop_stats]

# Scrub background artifacts/negative nodata bounds
cols_to_clean = ["Pop_Total", "Pop_Density_km2", "Pop_Mean_100m", "Pop_Max_100m"]
for col in cols_to_clean:
    result[col] = result[col].clip(lower=0.0)

# Format numerical structures for clean downstream ML parsing
result["Pop_Total"]       = result["Pop_Total"].round(0).astype("Int64")
result["Pop_Density_km2"] = result["Pop_Density_km2"].round(0).astype("Int64")
result["Pop_Mean_100m"]   = result["Pop_Mean_100m"].round(2)
result["Pop_Max_100m"]    = result["Pop_Max_100m"].round(2)

# Save the feature table
result.to_csv(output_file, index=False)

print("\n✨ Extraction completed successfully!")
print(f"Grid cells processed      : {len(result)}")
print(f"Total Combined Population : {result['Pop_Total'].sum():,}")
print(f"Mean population per km²   : {result['Pop_Density_km2'].mean():,.0f}")
print(f"Peak population in a cell : {result['Pop_Density_km2'].max():,}")
print(f"Empty cells (pop = 0)     : {(result['Pop_Total'] == 0).sum()}")
print(f"\n📂 Saved target feature matrix to: {output_file}")