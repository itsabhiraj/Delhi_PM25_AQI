import pandas as pd
import os

# Points directly to your newly downloaded fixed file
raw_path   = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\raw\MODIS\AOD_Delhi_Fixed_2019_2024.csv"
output_dir = r"C:\Users\ankur\OneDrive\Desktop\project_hamrock\Delhi_PM25_AI\data\processed\tables"
os.makedirs(output_dir, exist_ok=True)

if not os.path.exists(raw_path):
    print(f"❌ Cannot find the new file at: {raw_path}")
    print("Please ensure the downloaded file is renamed and moved exactly there.")
    exit()

print("Loading newly fixed raw satellite dataset...")
df = pd.read_csv(raw_path)

# Map Earth Engine's column name cleanly
if "Optical_Depth_047" in df.columns:
    df = df.rename(columns={"Optical_Depth_047": "AOD"})

# Clean date column parsing
df["Date"] = pd.to_datetime(df["Date"], errors='coerce')

# Drop GEE system tracking columns
drop_cols = [c for c in df.columns if c.startswith("system:") or c == ".geo"]
df = df.drop(columns=drop_cols, errors="ignore")

# Scale AOD values — MODIS stores integers multiplied by 1000
df["AOD"] = pd.to_numeric(df["AOD"], errors="coerce")
df["AOD"] = df["AOD"] * 0.001

# Remove missing data and any extreme outlier noise spikes above 5.0
df = df.dropna(subset=["AOD"])
df = df[(df["AOD"] >= 0) & (df["AOD"] <= 5.0)]

# Sort neatly by date
df = df.sort_values("Date").reset_index(drop=True)

output_path = os.path.join(output_dir, "AOD_Delhi_Clean.csv")
df.to_csv(output_path, index=False)

print(f"\n✅ Cleaning Complete!")
print(f"Total processed records : {len(df)}")
print(f"Date range              : {df['Date'].min().strftime('%Y-%m-%d')} ➔ {df['Date'].max().strftime('%Y-%m-%d')}")
print(f"AOD mean optical load   : {df['AOD'].mean():.3f}")