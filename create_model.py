# ============================================================
# create_model.py
# Train RandomForest on GSR + BPM
# Full analytics + saved visuals
# ============================================================

import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import pickle
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score
)
from sklearn.utils import resample

DATA_PATH = "data/stress_data.csv"
MODEL_DIR = "model"
os.makedirs(MODEL_DIR, exist_ok=True)

if not os.path.exists(DATA_PATH):
    raise FileNotFoundError("❌ Dataset not found. Run generate_dataset.py first.")

df = pd.read_csv(DATA_PATH)
print(f"✅ Data loaded: {df.shape}")

# Balance dataset just to be sure
max_class = df["Stress_Level"].value_counts().max()
df_balanced = pd.concat([
    resample(g, replace=True, n_samples=max_class, random_state=42)
    for _, g in df.groupby("Stress_Level")
])
df_balanced = df_balanced.sample(frac=1, random_state=42).reset_index(drop=True)

X = df_balanced[["GSR", "BPM"]]
y = df_balanced["Stress_Level"]

le = LabelEncoder()
y_encoded = le.fit_transform(y)

X_train, X_test, y_train, y_test = train_test_split(
    X, y_encoded, test_size=0.2, stratify=y_encoded, random_state=42
)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

model = RandomForestClassifier(
    n_estimators=300,
    max_depth=10,
    class_weight="balanced",
    random_state=42
)
model.fit(X_train_scaled, y_train)
print("✅ Model trained successfully!")

# Evaluation
y_pred = model.predict(X_test_scaled)
report = classification_report(
    le.inverse_transform(y_test), le.inverse_transform(y_pred), target_names=le.classes_
)
acc = accuracy_score(le.inverse_transform(y_test), le.inverse_transform(y_pred))
cm = confusion_matrix(le.inverse_transform(y_test), le.inverse_transform(y_pred), labels=le.classes_)

print(f"\nAccuracy: {acc*100:.2f}%")
print(report)

# Save report
with open(os.path.join(MODEL_DIR, "classification_report.txt"), "w") as f:
    f.write(f"Accuracy: {acc*100:.2f}%\n\n{report}")

# Confusion Matrix
plt.figure(figsize=(5, 4))
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
            xticklabels=le.classes_, yticklabels=le.classes_)
plt.title("Confusion Matrix - GSR+BPM")
plt.tight_layout()
plt.savefig(os.path.join(MODEL_DIR, "confusion_matrix.png"))
plt.close()

# Feature Importance
feat_imp = pd.Series(model.feature_importances_, index=X.columns)
plt.figure(figsize=(5, 3))
feat_imp.sort_values().plot(kind="barh", color="teal")
plt.title("Feature Importance (RandomForest)")
plt.tight_layout()
plt.savefig(os.path.join(MODEL_DIR, "feature_importance.png"))
plt.close()

# Correlation Heatmap
plt.figure(figsize=(5, 3))
sns.heatmap(df[["GSR", "BPM"]].corr(), annot=True, cmap="coolwarm", fmt=".2f")
plt.title("Feature Correlation")
plt.tight_layout()
plt.savefig(os.path.join(MODEL_DIR, "correlation_heatmap.png"))
plt.close()

# Save artifacts
with open(os.path.join(MODEL_DIR, "stress_model.pkl"), "wb") as f:
    pickle.dump(model, f)
with open(os.path.join(MODEL_DIR, "scaler.pkl"), "wb") as f:
    pickle.dump(scaler, f)
with open(os.path.join(MODEL_DIR, "label_encoder.pkl"), "wb") as f:
    pickle.dump(le, f)

print("\n💾 Model and analytics saved in 'model/' folder.")
print("✅ Training complete!")