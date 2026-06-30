import ee
import os

# Initialize Earth Engine API
try:
    ee.Initialize()
except Exception as e:
    print("❌ GEE Initialization failed. Please run 'earthengine authenticate' in your terminal first.")
    raise e

# ── Delhi Bounding Box ────────────────────────────────────────────────────────
# Hardcoded to perfectly encapsulate your 1,633 spatial mesh footprint
delhi_bbox = ee.Geometry.Rectangle([76.8, 28.4, 77.4, 28.9])

print("🌍 Querying WorldPop Global Project repository (100m resolution)...")
# Retrieve the unadjusted total population count dataset for India
worldpop = (
    ee.ImageCollection("WorldPop/GP/100m/pop")
    .filter(ee.Filter.eq("country", "IND"))
    .filter(ee.Filter.eq("year", 2020))
    .first()
    .clip(delhi_bbox)
)

print("🚀 Dispatching export request to cloud infrastructure task queue...")
# Configure direct export to Google Drive natively matching your project projection
task = ee.batch.Export.image.toDrive(
    image          = worldpop,
    description    = "Population_Delhi_2020",
    folder         = "Delhi_PM25_AI",
    fileNamePrefix = "Population_Density",
    region         = delhi_bbox,
    scale          = 100,            # Match native 100-meter pixel resolution
    crs            = "EPSG:32643",    # Pre-projected metric coordinate space
    maxPixels      = 1e9,
    fileFormat     = "GeoTIFF"
)

task.start()
print("\n✅ Population export initialization successfully deployed!")
print("🔗 Monitor progress at your GEE dashboard: https://code.earthengine.google.com/tasks")