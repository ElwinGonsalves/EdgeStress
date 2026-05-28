# analysis.py
# Run: python analysis.py
import os, json, argparse
import numpy as np, pandas as pd
from sklearn.model_selection import StratifiedKFold, GroupKFold, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, confusion_matrix, roc_curve, auc)
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
from datetime import datetime

# --------- Config ----------
CSV = "logs.csv"   # replace if different
OUTDIR = "analysis_outputs"
os.makedirs(OUTDIR, exist_ok=True)
RANDOM_STATE = 42

# --------- Helpers ----------
def save_fig(fig, name):
    path = os.path.join(OUTDIR, name)
    fig.savefig(path, bbox_inches="tight", dpi=200)
    print("Saved", path)

def compute_metrics(y_true, y_pred, y_prob=None, average='macro'):
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, average=average, zero_division=0)
    rec = recall_score(y_true, y_pred, average=average, zero_division=0)
    f1 = f1_score(y_true, y_pred, average=average, zero_division=0)
    auc_score = None
    if y_prob is not None:
        try:
            auc_score = roc_auc_score(pd.get_dummies(y_true), y_prob, average='macro')
        except:
            auc_score = None
    return {"accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "auc": auc_score}

# --------- Main ----------
def main():
    print("Loading", CSV)
    df = pd.read_csv(CSV, on_bad_lines='skip', engine='python')
    print("Columns:", df.columns.tolist())
    # Expected: columns containing gsr, bpm, label, optionally subject, hrv, timestamp, ibi
    # Try to auto-detect names
    cols = [c.lower() for c in df.columns]
    # Identify columns
    gsr_col = next((c for c in df.columns if 'gsr' in c.lower()), None)
    bpm_col = next((c for c in df.columns if 'bpm' in c.lower() or 'heart' in c.lower()), None)
    label_col = next((c for c in df.columns if 'label' in c.lower() or 'stress' in c.lower()), None)
    subject_col = next((c for c in df.columns if 'sub' in c.lower() or 'subject' in c.lower() or 'id'==c.lower()), None)
    time_col = next((c for c in df.columns if 'time' in c.lower() or 'timestamp' in c.lower()), None)

    print("Detected columns -> GSR:", gsr_col, "BPM:", bpm_col, "Label:", label_col, "Subject:", subject_col, "Time:", time_col)
    if gsr_col is None or bpm_col is None or label_col is None:
        print("ERROR: Could not find required columns (gsr, bpm, label). Please check CSV.")
        return

    # Basic cleaning
    df = df[[c for c in [gsr_col,bpm_col,label_col,subject_col,time_col] if c is not None]]
    df = df.dropna(subset=[gsr_col, bpm_col, label_col])
    df[label_col] = df[label_col].astype(str)

    # Encode labels
    le = LabelEncoder()
    df['label_enc'] = le.fit_transform(df[label_col])
    classes = list(le.classes_)
    print("Classes:", classes)

    # Feature engineering: basic stats in 5-second rolling window if time/index available,
    # but we will proceed with raw gsr,bpm plus simple features: gsr*bpm, gsr_diff, bpm_diff, rolling mean (if timestamps exist)
    df = df.reset_index(drop=True)
    df['gsr_bpm_mul'] = df[gsr_col] * df[bpm_col]
    df['gsr_diff'] = df[gsr_col].diff().fillna(0)
    df['bpm_diff'] = df[bpm_col].diff().fillna(0)
    df['gsr_sq'] = df[gsr_col]**2
    df['bpm_sq'] = df[bpm_col]**2

    features = ['gsr','bpm','gsr_bpm_mul','gsr_diff','bpm_diff','gsr_sq','bpm_sq']
    # ensure column names match
    features = [f if f in df.columns else None for f in features]
    features = [f for f in features if f is not None]

    X = df[[c for c in df.columns if c in features]].values
    y = df['label_enc'].values
    groups = df[subject_col].values if subject_col is not None else None

    # Scaling
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)

    # Save scaler
    joblib.dump(scaler, os.path.join(OUTDIR,"scaler.joblib"))

    results = {"meta": {"n_samples": len(df), "n_features": X.shape[1], "classes": classes}}

    # ----------------------
    # 1) Stratified K-Fold CV (k=5)
    # ----------------------
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    models = {
        "RandomForest": RandomForestClassifier(n_estimators=200, max_depth=None, random_state=RANDOM_STATE),
        "SVM": SVC(probability=True, kernel='rbf', C=1.0, random_state=RANDOM_STATE),
        "LogisticRegression": LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)
    }
    cv_results = {}
    for name, model in models.items():
        print("Running 5-fold CV for", name)
        accs=[]; precs=[]; recs=[]; f1s=[]; aucs=[]
        fold_idx=0
        for train_idx, test_idx in skf.split(Xs, y):
            fold_idx += 1
            X_train, X_test = Xs[train_idx], Xs[test_idx]
            y_train, y_test = y[train_idx], y[test_idx]
            m = model
            m.fit(X_train, y_train)
            y_pred = m.predict(X_test)
            y_prob = None
            if hasattr(m, "predict_proba"):
                y_prob = m.predict_proba(X_test)
            metrics = compute_metrics(y_test, y_pred, y_prob)
            accs.append(metrics['accuracy'])
            precs.append(metrics['precision'])
            recs.append(metrics['recall'])
            f1s.append(metrics['f1'])
            aucs.append(metrics['auc'] if metrics['auc'] is not None else np.nan)
        cv_results[name] = {
            "accuracy_mean": float(np.mean(accs)), "accuracy_std": float(np.std(accs)),
            "precision_mean": float(np.nanmean(precs)), "recall_mean": float(np.nanmean(recs)),
            "f1_mean": float(np.nanmean(f1s)), "auc_mean": float(np.nanmean(aucs))
        }
        print(name, cv_results[name])
    results['stratified_cv'] = cv_results

    # ----------------------
    # 2) Group-wise LOSO if subject column exists
    # ----------------------
    if groups is not None:
        print("Performing GroupKFold (LOSO) by subject")
        gkf = GroupKFold(n_splits=len(np.unique(groups)))
        loso_results = {}
        for name, model in models.items():
            accs=[]; precs=[]; recs=[]; f1s=[]; aucs=[]
            for train_idx, test_idx in gkf.split(Xs, y, groups):
                X_train, X_test = Xs[train_idx], Xs[test_idx]
                y_train, y_test = y[train_idx], y[test_idx]
                m = model
                m.fit(X_train, y_train)
                y_pred = m.predict(X_test)
                y_prob = m.predict_proba(X_test) if hasattr(m, "predict_proba") else None
                metrics = compute_metrics(y_test, y_pred, y_prob)
                accs.append(metrics['accuracy']); precs.append(metrics['precision']); recs.append(metrics['recall']); f1s.append(metrics['f1']); aucs.append(metrics['auc'] if metrics['auc'] is not None else np.nan)
            loso_results[name] = {
                "accuracy_mean": float(np.mean(accs)), "accuracy_std": float(np.std(accs)),
                "precision_mean": float(np.nanmean(precs)), "recall_mean": float(np.nanmean(recs)),
                "f1_mean": float(np.nanmean(f1s)), "auc_mean": float(np.nanmean(aucs))
            }
            print("LOSO", name, loso_results[name])
        results['loso'] = loso_results
    else:
        print("No subject column found; skipping LOSO.")

    # ----------------------
    # 3) Fit final model (RandomForest) on entire dataset and compute confusion matrix & save model
    # ----------------------
    final_model = RandomForestClassifier(n_estimators=200, random_state=RANDOM_STATE)
    final_model.fit(Xs,y)
    joblib.dump(final_model, os.path.join(OUTDIR,"rf_final.joblib"))

    y_pred = final_model.predict(Xs)
    y_prob = final_model.predict_proba(Xs) if hasattr(final_model, "predict_proba") else None
    cm = confusion_matrix(y, y_pred)
    # plot confusion matrix
    fig, ax = plt.subplots(figsize=(5,4))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=classes, yticklabels=classes, ax=ax)
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); ax.set_title("Confusion Matrix (RF, train)")
    save_fig(fig, "confusion_matrix_rf_train.png")

    # Save results JSON
    with open(os.path.join(OUTDIR,"results_summary.json"), "w") as f:
        json.dump(results, f, indent=2)
    print("Saved results_summary.json in", OUTDIR)

if __name__ == "__main__":
    main()
