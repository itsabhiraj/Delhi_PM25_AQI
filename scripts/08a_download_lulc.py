import ee

# Initialize explicitly with your active project ID
ee.Initialize(project='delhipollution')

# Unified broader bounding box to maintain perfect spatial alignment across features
delhi_bbox = ee.Geometry.Rectangle([76.50, 28.20, 77.70, 29.00])

print("Querying ESA WorldCover 10m Global Land Cover Map on GEE...")
# ── Load ESA WorldCover v200 (2021 Data Product) ─────────────────────────────
worldcover = (
    ee.ImageCollection("ESA/WorldCover/v200")
    .first()
    .select("Map")
    .clip(delhi_bbox)
)

print("Submitting high-resolution 10m GeoTIFF extraction pipeline to Google Drive...")
# ── Export as GeoTIFF ─────────────────────────────────────────────────────────
task = ee.batch.Export.image.toDrive(
    image          = worldcover,
    description    = "LULC_WorldCover_Delhi",
    folder         = "Delhi_PM25_AI",
    fileNamePrefix = "LULC_Delhi",
    region         = delhi_bbox,
    scale          = 10,             # Native ESA WorldCover 10-meter resolution
    crs            = "EPSG:32643",   # Projected Coordinate System matching your grid (UTM Zone 43N)
    maxPixels      = 1e9,
    fileFormat     = "GeoTIFF"
)

task.start()
print("\n🚀 Background LULC Export Deployed Successfully!")
print("Track its calculation progress here: https://code.earthengine.google.com/tasks")