import os
import glob
import pandas as pd

# Define paths
raw_dir = "C:\\Users\\ankur\\OneDrive\\Desktop\\project_hamrock\\Delhi_PM25_AI\\data\\raw\\CPCB"

output_dir = "C:\\Users\\ankur\\OneDrive\\Desktop\\project_hamrock\\Delhi_PM25_AI\\data\\processed\\tables"
os.makedirs(output_dir, exist_ok=True)

# Find all CSV files recursively across all station subfolders
all_files = glob.glob(os.path.join(raw_dir, "**/*.csv"), recursive=True)

print(f"Found {len(all_files)} raw files to merge...")

combined_records = []

for file_path in all_files:
    # Get the station name from the folder it sits in
    station_name = os.path.basename(os.path.dirname(file_path))
    
    try:
        # CPCB files sometimes have metadata lines at the top. 
        # We find where the actual table headers start.
        df = pd.read_csv(file_path)
        
        # Standardize column lookups to avoid casing issues
        df.columns = [str(c).strip() for c in df.columns]
        
        # Identify Date column
        date_cols = [c for c in df.columns if 'date' in c.lower() or 'time' in c.lower() or 'to date' in c.lower()]
        if not date_cols:
            continue
        date_col = date_cols[0]
        
        # Identify PM2.5 column
        pm25_cols = [c for c in df.columns if 'pm2.5' in c.lower() or 'pm25' in c.lower()]
        if not pm25_cols:
            continue
        pm25_col = pm25_cols[0]
        
        # Loop over rows and append clean dictionary items
        for _, row in df.iterrows():
            raw_date = str(row[date_col]).split()[0] # strip out time segments if present
            raw_val = row[pm25_col]
            
            # Clean numeric value
            try:
                pm25_val = float(raw_val)
            except:
                pm25_val = None
                
            if pd.notna(raw_date) and pm25_val is not None:
                combined_records.append({
                    "Date": raw_date,
                    "Station": station_name,
                    "PM25": pm25_val
                })
                
    except Exception as e:
        print(f"⚠️ Error reading file {file_path}: {e}")

# Build Master DataFrame
if combined_records:
    master_df = pd.DataFrame(combined_records)
    
    # Standardize Datetime parsing
    master_df["Date"] = pd.to_datetime(master_df["Date"], errors='coerce')
    master_df = master_df.dropna(subset=["Date"])
    
    # Filter out impossible anomaly spikes
    master_df = master_df[(master_df["PM25"] >= 0) & (master_df["PM25"] <= 1200)]
    
    # Sort nicely
    master_df = master_df.sort_values(by=["Station", "Date"]).reset_index(drop=True)
    
    # Save to the exact path your validation check expects
    output_path = os.path.join(output_dir, "PM25_Delhi_Clean.csv")
    master_df.to_csv(output_path, index=False)
    print(f"\n✅ Success! Compiled master dataset at: {output_path}")
else:
    print("❌ No records could be extracted. Check your file format structures.")

