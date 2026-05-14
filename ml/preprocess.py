#1
import pandas as pd
import numpy as np
import os
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
import pickle

DATA_FOLDER = "../data"

def load_all_data():
    print("Loading all CSV files...")
    dfs = []
    
    for file in os.listdir(DATA_FOLDER):
        if file.endswith('.csv'):
            path = os.path.join(DATA_FOLDER, file)
            print(f"  Loading {file}...")
            df = pd.read_csv(path, encoding='utf-8', low_memory=False)
            dfs.append(df)
    
    combined = pd.concat(dfs, ignore_index=True)
    print(f"Total rows loaded: {len(combined)}")
    return combined

def clean_data(df):
    print("\nCleaning data...")
    
    # Strip spaces from column names
    df.columns = df.columns.str.strip()
    
    # Drop rows with missing values
    df = df.dropna()
    
    # Replace infinite values with NaN then drop
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.dropna()
    
    print(f"Rows after cleaning: {len(df)}")
    return df

def prepare_features(df):
    print("\nPreparing features...")
    
    # Separate features and labels
    X = df.drop(columns=['Label'])
    y = df['Label']
    
    # Keep only numeric columns
    X = X.select_dtypes(include=[np.number])
    
    print(f"Features shape: {X.shape}")
    print(f"Label distribution:\n{y.value_counts()}")
    
    # Encode labels to numbers
    # BENIGN = 0, everything else = 1 (attack)
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)
    
    # Print what each number means
    print(f"\nLabel encoding:")
    for i, label in enumerate(le.classes_):
        print(f"  {label} = {i}")
    
    # Scale features to same range (important for neural networks)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    return X_scaled, y_encoded, le, scaler, X.columns.tolist()

def split_data(X, y):
    print("\nSplitting into train/val/test sets...")
    
    # First split: 80% train, 20% temp
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Second split: split temp into 50/50 = 10% val, 10% test
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.5, random_state=42, stratify=y_temp
    )
    
    print(f"  Train: {len(X_train)} rows")
    print(f"  Val:   {len(X_val)} rows")
    print(f"  Test:  {len(X_test)} rows")
    
    return X_train, X_val, X_test, y_train, y_val, y_test

def save_preprocessed(X_train, X_val, X_test, y_train, y_val, y_test, scaler, le, feature_names):
    print("\nSaving preprocessed data...")
    
    os.makedirs("../data/processed", exist_ok=True)
    
    np.save("../data/processed/X_train.npy", X_train)
    np.save("../data/processed/X_val.npy", X_val)
    np.save("../data/processed/X_test.npy", X_test)
    np.save("../data/processed/y_train.npy", y_train)
    np.save("../data/processed/y_val.npy", y_val)
    np.save("../data/processed/y_test.npy", y_test)
    
    with open("../data/processed/scaler.pkl", "wb") as f:
        pickle.dump(scaler, f)
    
    with open("../data/processed/label_encoder.pkl", "wb") as f:
        pickle.dump(le, f)
        
    with open("../data/processed/feature_names.pkl", "wb") as f:
        pickle.dump(feature_names, f)
    
    print("Saved to ../data/processed/")

if __name__ == "__main__":
    df = load_all_data()
    df = clean_data(df)
    X, y, le, scaler, feature_names = prepare_features(df)
    X_train, X_val, X_test, y_train, y_val, y_test = split_data(X, y)
    save_preprocessed(X_train, X_val, X_test, y_train, y_val, y_test, scaler, le, feature_names)
    print("\nPreprocessing complete!")