# ============================================================
# generate_dataset.py
# Creates a balanced synthetic dataset for stress detection
# using GSR + BPM (no HRV)
# ============================================================

import pandas as pd
import numpy as np
import os

os.makedirs("data", exist_ok=True)

N = 2000  # total samples

# Generate realistic physiological ranges
low = pd.DataFrame({
    "GSR": np.random.uniform(0.1, 0.35, N//3),
    "BPM": np.random.uniform(55, 80, N//3),
    "Stress_Level": "Low"
})
normal = pd.DataFrame({
    "GSR": np.random.uniform(0.35, 0.75, N//3),
    "BPM": np.random.uniform(80, 100, N//3),
    "Stress_Level": "Normal"
})
high = pd.DataFrame({
    "GSR": np.random.uniform(0.75, 1.5, N//3),
    "BPM": np.random.uniform(100, 130, N//3),
    "Stress_Level": "High"
})

# Combine and shuffle
df = pd.concat([low, normal, high], ignore_index=True)
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

# Save to CSV
df.to_csv("data/stress_data.csv", index=False)
print("✅ Synthetic dataset generated successfully at 'data/stress_data.csv'")
print(df.head())
print(df["Stress_Level"].value_counts())