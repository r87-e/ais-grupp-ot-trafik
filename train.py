"""
train.py
Train an IsolationForest anomaly detector on normal Modbus register traffic,
then evaluate it against ground-truth anomaly labels.

Usage:
    python train.py

Output:
    Prints precision, recall, and F1 against injected anomalies.
    Saves model + feature metadata to model.joblib.
"""

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score

from generate_data import generate

# ------------------------------------------------------------------
# Config
# ------------------------------------------------------------------
CONTAMINATION = 0.08   # Rough fraction of anomalies expected in stream
RANDOM_STATE = 42
MODEL_PATH = "model.joblib"


def main():
    print("Generating synthetic Modbus data...")
    X, labels = generate()

    # Train ONLY on rows the simulator marks as normal so the model learns
    # what normal looks like -- this mirrors real deployment (train offline
    # on a clean capture, then run inference on live traffic).
    normal_mask = ~labels
    X_train = X[normal_mask]

    print(f"  Total samples    : {len(X)}")
    print(f"  Training (normal): {len(X_train)}")
    print(f"  Anomalous (held) : {labels.sum()}")
    print()

    # ------------------------------------------------------------------
    # Train
    # ------------------------------------------------------------------
    model = IsolationForest(
        n_estimators=200,
        contamination=CONTAMINATION,
        random_state=RANDOM_STATE,
    )
    model.fit(X_train)

    # ------------------------------------------------------------------
    # Evaluate on the full dataset
    # ------------------------------------------------------------------
    # IsolationForest predict: -1 = anomaly, +1 = normal
    raw_pred = model.predict(X)
    y_pred = (raw_pred == -1).astype(int)  # 1 = anomaly
    y_true = labels.astype(int)

    precision = precision_score(y_true, y_pred, zero_division=0)
    recall    = recall_score(y_true, y_pred, zero_division=0)
    f1        = f1_score(y_true, y_pred, zero_division=0)

    print("== Evaluation against injected anomalies ==")
    print(f"  Precision : {precision:.2f}")
    print(f"  Recall    : {recall:.2f}")
    print(f"  F1        : {f1:.2f}")
    print()

    # ------------------------------------------------------------------
    # Per-anomaly-type breakdown (informational)
    # ------------------------------------------------------------------
    windows = {
        "setpoint spike  (rows 200-230)": slice(200, 231),
        "stuck sensor    (rows 500-560)": slice(500, 561),
        "out-of-range    (rows 900-940)": slice(900, 941),
    }
    print("== Per-anomaly-type detection ==")
    for name, sl in windows.items():
        detected = int(y_pred[sl].sum())
        total    = sl.stop - sl.start
        print(f"  {name}: {detected}/{total} rows flagged")
    print()

    # ------------------------------------------------------------------
    # Save
    # ------------------------------------------------------------------
    artifact = {
        "model": model,
        "feature_columns": list(X.columns),
        "contamination": CONTAMINATION,
    }
    joblib.dump(artifact, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")


if __name__ == "__main__":
    main()
