"""
generate_data.py
Synthesize a deterministic Modbus holding-register time series for a
water-treatment process. Simulates four registers sampled every second:

  tank_level      [0-100 cm]   -- oscillates around 50 under normal PID control
  flow_rate       [0-20 L/s]   -- follows tank level with a slight lag
  pump_setpoint   [0-100 %]    -- operator setpoint, normally 40-60 %
  valve_state     [0 or 1]     -- discrete open/closed, changes slowly

Three anomaly types are injected (realistic ICS attack patterns):
  1. Setpoint spike    -- sudden jump to 95 % (simulates a Modbus FC6 write)
  2. Stuck sensor      -- tank_level flat-lines (sensor freeze or spoofing)
  3. Out-of-range tank -- tank level drops below safe minimum (overflow attempt)
"""

import numpy as np
import pandas as pd

SEED = 42
N_SAMPLES = 1_200  # 20 minutes at 1 Hz

# Normal pump_setpoint range: 40-65 %.
# This is wider than the default so a slow drift to 80+ % stays inside the
# rolling-window mean envelope long enough to demonstrate evasion in attack.py.
SETPOINT_CENTER = 50.0
SETPOINT_RANGE  = 12.0   # oscillates +/- 12 around center (38-62 %)


def _build_normal(rng: np.random.Generator, n: int) -> pd.DataFrame:
    """Generate baseline oscillating register values."""
    t = np.arange(n)

    # Tank level: slow sine wave plus white noise
    tank_level = 50 + 12 * np.sin(2 * np.pi * t / 300) + rng.normal(0, 1.0, n)
    tank_level = np.clip(tank_level, 20, 80)

    # Flow rate: correlated with tank level, small lag
    flow_rate = 10 + 0.15 * tank_level + rng.normal(0, 0.5, n)
    flow_rate = np.clip(flow_rate, 0, 20)

    # Pump setpoint: oscillates slowly with operator adjustments
    pump_setpoint = SETPOINT_CENTER + SETPOINT_RANGE * np.sin(2 * np.pi * t / 600)
    pump_setpoint += rng.normal(0, 0.8, n)
    pump_setpoint = np.clip(pump_setpoint, 38, 62)

    # Valve state: mostly open (1), rare toggles
    valve_state = np.ones(n)
    toggle_idx = rng.choice(n, size=4, replace=False)
    for idx in toggle_idx:
        valve_state[max(0, idx - 10):idx] = 0.0

    return pd.DataFrame({
        "tank_level": tank_level,
        "flow_rate": flow_rate,
        "pump_setpoint": pump_setpoint,
        "valve_state": valve_state,
    })


def inject_anomalies(df: pd.DataFrame, rng: np.random.Generator) -> pd.Series:
    """
    Inject three anomaly windows into df (in-place) and return a boolean
    label Series (True = anomalous timestep).
    """
    n = len(df)
    labels = pd.Series(False, index=df.index, name="anomaly")

    # 1. Setpoint spike: FC6 write pushes pump_setpoint to 95 %
    spike_start = 200
    spike_end = 230
    df.loc[spike_start:spike_end, "pump_setpoint"] = 95.0
    labels.loc[spike_start:spike_end] = True

    # 2. Stuck sensor: tank_level freezes at last-good value
    stuck_start = 500
    stuck_end = 560
    stuck_value = float(df.loc[stuck_start - 1, "tank_level"])
    df.loc[stuck_start:stuck_end, "tank_level"] = stuck_value
    labels.loc[stuck_start:stuck_end] = True

    # 3. Out-of-range: tank level drops far below safe minimum
    oor_start = 900
    oor_end = 940
    df.loc[oor_start:oor_end, "tank_level"] = rng.uniform(2, 8, oor_end - oor_start + 1)
    labels.loc[oor_start:oor_end] = True

    return labels


def build_features(df: pd.DataFrame, window: int = 10) -> pd.DataFrame:
    """
    Compute rolling statistical features over a short window.
    Each row summarises the recent history visible at that timestep.
    """
    features = {}
    for col in ["tank_level", "flow_rate", "pump_setpoint"]:
        rolling = df[col].rolling(window=window, min_periods=1)
        features[f"{col}_mean"] = rolling.mean()
        features[f"{col}_std"] = rolling.std().fillna(0)
        features[f"{col}_min"] = rolling.min()
        features[f"{col}_max"] = rolling.max()
        # Rate of change: current minus previous value
        features[f"{col}_roc"] = df[col].diff().fillna(0)

    features["valve_state"] = df["valve_state"]
    return pd.DataFrame(features, index=df.index)


def generate(seed: int = SEED, n: int = N_SAMPLES):
    """
    Return (X_features, labels) where:
      X_features  DataFrame, shape (n, n_features)
      labels      Series[bool], True where anomaly was injected
    """
    rng = np.random.default_rng(seed)
    df = _build_normal(rng, n)
    labels = inject_anomalies(df, rng)
    X = build_features(df, window=10)
    return X, labels


if __name__ == "__main__":
    X, labels = generate()
    print(f"Samples: {len(X)}, features: {X.shape[1]}, anomalous rows: {labels.sum()}")
    print(X.describe().round(2))
