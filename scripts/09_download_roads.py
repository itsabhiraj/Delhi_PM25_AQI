import osmnx as ox
import geopandas as gpd
import os

output_dir = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\raw\OSM"
# Changed filename to completely bypass the Windows file lock issue
output_path = os.path.join(output_dir, "Delhi_Roads_v2.gpkg")

os.makedirs(output_dir, exist_ok=True)
ox.settings.use_cache = False  

print("Connecting to OpenStreetMap Overpass API...")
print("Fetching high-density network (drive_service)...")

try:
    # 1. Download all public drivable and neighborhood service lanes
    G = ox.graph_from_place("Delhi, India", network_type="drive_service", retain_all=False)
    nodes, edges = ox.graph_to_gdfs(G)
    
    print(f"Initial Segments: {len(edges)}")
    
    # 2. CRITICAL FIX: Reproject to metric UTM Zone 43N first!
    print("🔄 Projecting network coordinates to UTM Zone 43N (EPSG:32643)...")
    edges = edges.to_crs(epsg=32643)
    
    # 3. FORCE RECALCULATE LENGTH FROM METRIC GEOMETRY SHAPES
    print("📐 Overriding API lengths with absolute metric geometry measurements...")
    edges["length"] = edges.geometry.length
    
    # Keep essential columns
    keep_cols = ["geometry", "highway", "length", "name"]
    available_cols = [c for c in keep_cols if c in edges.columns]
    edges = edges[available_cols].copy()
    
    # 4. Save clean file
    edges.to_file(output_path, driver="GPKG")
    
    print("\n✅ Upgraded Road Dataset Generated Successfully!")
    print(f"Total Segments : {len(edges)}")
    print(f"Total Network Distance: {edges['length'].sum() / 1000:.2f} km")
    
except Exception as e:
    print(f"❌ Execution failed: {e}")
