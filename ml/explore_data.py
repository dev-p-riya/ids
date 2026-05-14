import pandas as pd
import os

# Path to your data folder
DATA_FOLDER = "../data"

# Get all CSV files in the data folder
csv_files = [f for f in os.listdir(DATA_FOLDER) if f.endswith('.csv')]
print("Files found:")
for f in csv_files:
    print(f"  - {f}")

# Load the first file to explore
first_file = os.path.join(DATA_FOLDER, csv_files[0])
print(f"\nLoading: {csv_files[0]}")

df = pd.read_csv(first_file, encoding='utf-8', low_memory=False)

print(f"\nShape: {df.shape[0]} rows, {df.shape[1]} columns")

print(f"\nColumn names:")
for col in df.columns:
    print(f"  - {col}")

print(f"\nLabel column values (attack types):")
# Find the label column - it might be named differently
label_col = None
for col in df.columns:
    if 'label' in col.lower():
        label_col = col
        break

if label_col:
    print(df[label_col].value_counts())
else:
    print("No label column found - last column is:")
    print(df.iloc[:, -1].value_counts())

print(f"\nFirst 3 rows:")
print(df.head(3))

print(f"\nAny missing values?")
print(df.isnull().sum()[df.isnull().sum() > 0])