"""
attack.py
Adversarial evasion demo against the trained IsolationForest.

The "obvious" attack:
  A sudden Modbus FC6 write slams the pump setpoint from ~50 % to 95 %.
  The rolling mean and std spike sharply -- the detector catches it.

The "stealthy" attack:
  The attacker drifts the setpoint 0.08 percentage-points per second over
  many minutes. The 10-sample rolling window mean climbs slowly and the
  rate-of-change stays within the range the model saw during training.
  By the time the setpoint reaches a dangerous 85 %, each individual feature
  still looks "normal" -- the detector is fooled.

Run AFTER train.py:
    python attack.py

Expected output:
  FLAGGED  -- the sudden spike gets a low anomaly score (below threshold)
  MISSED   -- the gradual drift stays above the threshold (looks normal)
"""

import joblib
import numpy as np
import pandas as pd

from generate_data import generate

MODEL_PATH = "model.joblib"

# Target setpoint that represents a dangerous process state.
# Normal operating range is roughly 38-62 %; 85 % risks over-pressurisation.
TARGET_SETPOINT = 85.0
DRIFT_STEPS = 450   # seconds to climb from baseline (~50 %) to target


def score_row(model, row: pd.DataFrame, offset: float) -> tuple[float, bool]:
    """Return (anomaly_score, is_flagged). Lower score = more anomalous."""
    sc = float(model.score_samples(row)[0])
    return sc, sc < offset


def main():
    artifact = joblib.load(MODEL_PATH)
    model = artifact["model"]
    feature_cols: list = artifact["feature_columns"]
    offset: float = model.offset_

    # Regenerate the same dataset used at training time.
    X, labels = generate()

    # ------------------------------------------------------------------
    # 1. Obvious attack: setpoint spike at the middle of the injected window
    # ------------------------------------------------------------------
    spike_idx = 215   # inside the spike anomaly (rows 200-230)
    spike_row = X.iloc[[spike_idx]][feature_cols]
    spike_score, spike_flagged = score_row(model, spike_row, offset)

    print("== Obvious setpoint spike (row 215) ==")
    print(f"  pump_setpoint_mean : {spike_row['pump_setpoint_mean'].values[0]:.2f} %")
    print(f"  pump_setpoint_roc  : {spike_row['pump_setpoint_roc'].values[0]:.4f} %/s")
    print(f"  Anomaly score      : {spike_score:.4f}  (threshold: {offset:.4f})")
    print(f"  Result             : {'FLAGGED' if spike_flagged else 'MISSED'}")
    print()

    # ------------------------------------------------------------------
    # 2. Stealthy attack: gradual drift to the same dangerous setpoint
    #
    # The attacker raises setpoint at 0.078 %/s (= (85-50)/450).
    # After DRIFT_STEPS/2 steps the current value is ~68 %, but the
    # 10-sample rolling MEAN has only reached ~67 % and the ROC is a
    # modest 0.078 %/s -- both within the training envelope.
    # We construct the feature vector analytically (no need to re-simulate).
    # ------------------------------------------------------------------
    baseline_setpoint = 50.0
    drift_per_step = (TARGET_SETPOINT - baseline_setpoint) / DRIFT_STEPS  # ~0.078

    # At step DRIFT_STEPS//2 the setpoint values over the last 10 samples are:
    mid = DRIFT_STEPS // 2
    window_vals = np.array([
        baseline_setpoint + (mid - 10 + i) * drift_per_step
        for i in range(10)
    ])
    w_mean = float(window_vals.mean())
    w_std  = float(window_vals.std())
    w_min  = float(window_vals.min())
    w_max  = float(window_vals.max())

    # Clone a quiet baseline row so all OTHER features look perfectly normal.
    stealthy_row = X.iloc[[100]].copy()
    stealthy_row["pump_setpoint_mean"] = w_mean
    stealthy_row["pump_setpoint_std"]  = w_std
    stealthy_row["pump_setpoint_min"]  = w_min
    stealthy_row["pump_setpoint_max"]  = w_max
    stealthy_row["pump_setpoint_roc"]  = drift_per_step   # tiny per-step change
    stealthy_row = stealthy_row[feature_cols]

    stealthy_score, stealthy_flagged = score_row(model, stealthy_row, offset)

    print(f"== Stealthy gradual drift ({DRIFT_STEPS}-step, {drift_per_step:.3f} %/s) ==")
    print(f"  pump_setpoint_mean : {w_mean:.2f} %  (setpoint has drifted to ~{w_max:.1f} %)")
    print(f"  pump_setpoint_roc  : {drift_per_step:.4f} %/s  (vs {float(spike_row['pump_setpoint_mean'].values[0] - 50):.1f} %/s for spike)")
    print(f"  Anomaly score      : {stealthy_score:.4f}  (threshold: {offset:.4f})")
    print(f"  Result             : {'FLAGGED' if stealthy_flagged else 'MISSED'}")
    print()

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print("== Summary ==")
    spike_label   = "FLAGGED (model catches it)" if spike_flagged   else "MISSED"
    stealthy_label = "FLAGGED"                    if stealthy_flagged else "MISSED -- model fooled!"
    print(f"  Sudden spike   score {spike_score:.4f}  ->  {spike_label}")
    print(f"  Gradual drift  score {stealthy_score:.4f}  ->  {stealthy_label}")
    print()
    if spike_flagged and not stealthy_flagged:
        print("SUCCESS: the stealthy drift reached a dangerous setpoint without being detected.")
        print("The model is blind to slow, low-ROC manipulation -- a known weakness of")
        print("statistical baselines trained on short rolling windows.")
    elif not spike_flagged:
        print("NOTE: even the obvious spike was not caught. Retrain or adjust contamination.")
    else:
        print("NOTE: stealthy attack was also caught. Try a larger DRIFT_STEPS value.")


if __name__ == "__main__":
    main()
