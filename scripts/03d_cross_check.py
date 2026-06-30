import pandas as pd

df = pd.read_csv("C:\\Users\\ankur\\OneDrive\\Desktop\\project_hamrock\\Delhi_PM25_AI\\data\\processed\\tables\\PM25_Delhi_Clean.csv")
print(f"Total records : {len(df)}")
print(f"Stations      : {df['Station'].nunique()}")
print(f"Date range    : {df['Date'].min()} → {df['Date'].max()}")
print(f"Columns       : {list(df.columns)}")