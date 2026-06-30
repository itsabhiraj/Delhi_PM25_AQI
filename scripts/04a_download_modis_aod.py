import ee

# 1. Initialize Google Earth Engine
ee.Initialize(project='delhipollution') # <-- Replace with your real project ID

print("Loading expanded Delhi NCR boundary geometry...")
# Slightly broader bounding box to guarantee pixel intersections over the region
delhi_bbox = ee.Geometry.Rectangle([76.50, 28.20, 77.70, 29.00])

start_date = "2019-01-01"
end_date   = "2024-12-31" 

print("Building MODIS AOD collection filter...")
collection = (
    ee.ImageCollection("MODIS/061/MCD19A2_GRANULES")
    .filterBounds(delhi_bbox)
    .filterDate(start_date, end_date)
    .select("Optical_Depth_047")
)

# 2. Robust Map-Reduce Operation
def extract_daily_aod(image):
    date = ee.Date(image.get("system:time_start")).format("YYYY-MM-dd")
    
    # Calculate mean over region
    stats = image.reduceRegion(
        reducer    = ee.Reducer.mean(),
        geometry   = delhi_bbox,
        scale      = 1000,          # 1km resolution
        maxPixels  = 1e9,
        bestEffort = True
    )
    
    # Fallback to -9999 if the data is null, preventing GEE from dropping the column
    aod_value = ee.Algorithms.If(stats.get("Optical_Depth_047"), stats.get("Optical_Depth_047"), -9999)
    
    return ee.Feature(None, {
        "Date": date,
        "Optical_Depth_047": aod_value
    })

print("Submitting optimized cloud calculation task to Google servers...")
aod_features = collection.map(extract_daily_aod)

# Filter out the fallback -9999 values right on the server to keep your CSV clean
valid_features = ee.FeatureCollection(aod_features).filter(ee.Filter.neq("Optical_Depth_047", -9999))

# 3. Export to Drive with a distinct name
task = ee.batch.Export.table.toDrive(
    collection      = valid_features,
    description     = "MODIS_AOD_Delhi_Fixed",
    folder          = "Delhi_PM25_AI",
    fileNamePrefix  = "AOD_Delhi_Fixed_2019_2024",
    fileFormat      = "CSV"
)
task.start()

print("\n🚀 Success! Background export job 'MODIS_AOD_Delhi_Fixed' has started.")
print("Monitor it here: https://code.earthengine.google.com/tasks")