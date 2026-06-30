import os
import shutil
import re
import pandas as pd

downloads_dir = os.path.expanduser("C:\\Users\\ankur\\OneDrive\\Desktop\\project_hamrock\\Delhi_PM25_AI\\data\\raw\\CPCB\\mess_up")
target_base_dir = "C:\\Users\\ankur\\OneDrive\\Desktop\\project_hamrock\\Delhi_PM25_AI\\data\\raw\\CPCB"

print(f"Scanning downloads folder: {downloads_dir}...")

# Match any variation of your downloaded files
files = [f for f in os.listdir(downloads_dir) if f.startswith("raw_data_data_") and f.endswith(".csv")]

if not files:
    print("❌ No matching CPCB files found in Downloads folder!")
    exit()

print(f"Found {len(files)} files to inspect and organize.\n")

for filename in files:
    source_path = os.path.join(downloads_dir, filename)
    
    # 1. Extract clean station name
    match = re.search(r"raw_data_data_(.+?),_delhi", filename.lower())
    if match:
        station_raw = match.group(1)
        station_name = "".join([word.capitalize() for word in station_raw.replace("_", " ").split()])
    else:
        station_name = "UnknownStation"
        
    # 2. Look INSIDE the file to find the actual year
    try:
        # Read just the first few data rows to peek at the date column
        sample_df = pd.read_csv(source_path, nrows=5)
        
        # CPCB files usually have 'Date', 'Timestamp', or the first column as date
        date_col = [col for col in sample_df.columns if 'date' in col.lower() or 'time' in col.lower()][0]
        
        # Extract the year from the first valid date string
        first_date = str(sample_df[date_col].iloc[0])
        # Pulls out a 4-digit number like 2019, 2022, etc.
        year_match = re.search(r"\d{4}", first_date)
        
        if year_match:
            file_year = year_match.group(0)
        else:
            file_year = "UnknownYear"
            
    except Exception as e:
        print(f"⚠️ Could not read date inside {filename}, marking year as unknown. Error: {e}")
        file_year = "UnknownYear"
        
    # 3. Create destination folder structure
    station_folder = os.path.join(target_base_dir, station_name)
    os.makedirs(station_folder, exist_ok=True)
    
    # 4. Generate the new destination name (e.g., Alipur_2019.csv)
    new_filename = f"{station_name}_{file_year}.csv"
    dest_path = os.path.join(station_folder, new_filename)
    
    # Handle duplicate files if you downloaded the same year twice
    counter = 1
    while os.path.exists(dest_path):
        new_filename = f"{station_name}_{file_year}_{counter}.csv"
        dest_path = os.path.join(station_folder, new_filename)
        counter += 1
        
    # 5. Move the file
    shutil.move(source_path, dest_path)
    print(f"🚚 Organized: {filename} ➔ {station_name}/{new_filename}")

print(f"\n✅ All set! Run your main merge script next.")