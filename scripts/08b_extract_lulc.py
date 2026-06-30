import numpy as np
import rasterio
import geopandas as gpd
import pandas as pd
from rasterio.mask import mask
from shapely.geometry import mapping
import os

# ── Corrected Relative Paths ──────────────────────────────────────────────────
grid_path  = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\processed\vectors\Delhi_Grid_1km.shp"
lulc_path  = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\raw\LULC\LULC_Delhi.tif"
output_dir = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\processed\tables"
os.makedirs(output_dir, exist_ok=True)

# ── Validation Checks ─────────────────────────────────────────────────────────
for file_p in [grid_path, lulc_path]:
    if not os.path.exists(file_p):
        print(f"❌ ERROR: Missing required file path at ➔ {file_p}")
        print("Please verify the file has finished downloading and is placed correctly.")
        exit()

# ── LULC class mapping ────────────────────────────────────────────────────────
lulc_classes = {
    10 : "Tree_cover",
    20 : "Shrubland",
    30 : "Grassland",
    40 : "Cropland",
    50 : "Built_up",
    60 : "Bare_land",
    80 : "Water",
}

# ── Load 1km Data Grid ────────────────────────────────────────────────────────
grid = gpd.read_file(grid_path)
print(f"Target Grid Cells: {len(grid)}")

# ── Extract LULC per grid cell ────────────────────────────────────────────────
results = []

print("\n🏗️ Extracting high-resolution pixel matrices per grid polygon...")
with rasterio.open(lulc_path) as src:
    print(f"LULC Raster CRS : {src.crs}")
    print(f"Raster Pixel Res: {src.res} (10m Resolution)")
    
    # Verify vector projection matches raster layout exactly
    if grid.crs != src.crs:
         print("🔄 Aligning coordinate reference frames...")
         grid = grid.to_crs(src.crs)
    
    for idx, row in grid.iterrows():
        geom = [mapping(row.geometry)]
        
        try:
            # Mask out raster arrays completely matching the bounding box polygon
            out_image, _ = mask(src, geom, crop=True, nodata=0)
            pixels = out_image.flatten()
            pixels = pixels[pixels > 0]   # Remove background mask / nodata values
            
            total = len(pixels)
            
            record = {
                "Grid_ID" : row["Grid_ID"],
                "Lat"     : row["Lat"],
                "Lon"     : row["Lon"],
            }
            
            # Calculate composition fraction percentages of each terrain class
            for class_val, class_name in lulc_classes.items():
                count = np.sum(pixels == class_val)
                record[f"Pct_{class_name}"] = (
                    round((count / total) * 100, 2) if total > 0 else 0.0
                )
            
            # Derived compound columns for machine learning features
            record["Pct_Vegetation"] = round(
                record["Pct_Tree_cover"] +
                record["Pct_Shrubland"] +
                record["Pct_Grassland"], 2
            )
            record["Pct_Urban"] = record["Pct_Built_up"]
            
            results.append(record)
            
        except Exception as e:
            print(f"⚠️ Cell {row['Grid_ID']} matrix calculation skipped: {e}")
            continue

# ── Build DataFrame and Clean Boundaries ──────────────────────────────────────
lulc_df = pd.DataFrame(results)

# ── Save Feature Matrix ───────────────────────────────────────────────────────
output_path = os.path.join(output_dir, "LULC_Delhi.csv")
lulc_df.to_csv(output_path, index=False)

print(f"\n✅ Land use land cover processing complete!")
print(f"Grid cells successfully mapped : {len(lulc_df)}")
print(f"\nMean regional land cover composition profiles:")

for col in [c for c in lulc_df.columns if c.startswith("Pct_")]:
    print(f"  {col:25s}: {lulc_df[col].mean():.1f}%")

print(f"\nSaved master LULC feature matrix directly to: {output_path}")