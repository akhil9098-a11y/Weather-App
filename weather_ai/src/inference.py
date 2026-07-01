"""
weather_ai/src/inference.py
=============================
End-to-end inference: given a location and date, fetch latest MODIS data,
preprocess it, run the ensemble, and return a human-readable 7-day forecast.

Main entry point:
  predict_weather(lat, lon, start_date, days_ahead)
    → pd.DataFrame with one row per forecast day

Also provides:
  load_pipeline()      : load scaler + ensemble models
  format_forecast()    : print a rich forecast table to console
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

try:
    from . import config
except ImportError:
    import config
try:
    from .preprocessing import load_features, impute_missing, normalise, load_scaler, create_sequences
except ImportError:
    from preprocessing import load_features, impute_missing, normalise, load_scaler, create_sequences

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────
# Pipeline loader
# ─────────────────────────────────────────────────────────

def load_pipeline(
    xgb_path:      Optional[Path] = None,
    cnn_lstm_path: Optional[Path] = None,
    scaler_path:   Optional[Path] = None,
) -> dict:
    """
    Load all saved artefacts required for inference.

    Parameters
    ----------
    xgb_path      : path to XGBoost joblib file
    cnn_lstm_path : path to Keras model directory
    scaler_path   : path to joblib-serialised MinMaxScaler

    Returns
    -------
    dict with keys: 'xgb', 'lstm', 'scaler', 'ensemble'
    """
    try:
        from .model_xgboost import load_xgb
    except ImportError:
        from model_xgboost import load_xgb
    try:
        from .model_cnn_lstm import load_cnn_lstm
    except ImportError:
        from model_cnn_lstm import load_cnn_lstm
    try:
        from .ensemble import EnsemblePredictor
    except ImportError:
        from ensemble import EnsemblePredictor

    if xgb_path is None:
        xgb_path = config.XGB_DIR / "xgb_model.joblib"
    if cnn_lstm_path is None:
        cnn_lstm_path = config.CNN_LSTM_DIR / "model"
    if scaler_path is None:
        scaler_path = config.PROCESSED_DIR / "scaler.joblib"

    scaler   = load_scaler(scaler_path)
    xgb      = load_xgb(xgb_path)
    lstm     = load_cnn_lstm(cnn_lstm_path)

    ensemble = EnsemblePredictor(
        xgb_path      = xgb_path,
        cnn_lstm_path = cnn_lstm_path,
    )
    # Reuse already-loaded models to avoid double loading
    ensemble.xgb_model  = xgb
    ensemble.lstm_model = lstm

    return {"xgb": xgb, "lstm": lstm, "scaler": scaler, "ensemble": ensemble}


# ─────────────────────────────────────────────────────────
# Core inference function
# ─────────────────────────────────────────────────────────

def predict_weather(
    feature_parquet:  Path,
    start_date:       str | date,
    pipeline:         Optional[dict] = None,
    forecast_days:    int  = config.FORECAST_DAYS,
    lookback_days:    int  = config.LOOKBACK_DAYS,
    target_cols:      Optional[list[str]] = None,
) -> pd.DataFrame:
    """
    Generate a multi-day weather forecast from the processed feature file.

    Parameters
    ----------
    feature_parquet : path to the Parquet feature file
    start_date      : date from which to forecast (model uses the preceding
                      `lookback_days` days as input context)
    pipeline        : dict from load_pipeline() — loaded once and reused
    forecast_days   : number of forecast days to return
    lookback_days   : input window size (must match training config)
    target_cols     : list of variable names to include in the output

    Returns
    -------
    pd.DataFrame with DatetimeIndex (one row per forecast day) and columns
    matching target_cols, in original physical units.
    """
    if target_cols is None:
        target_cols = config.TARGET_COLUMNS

    # Load and preprocess features
    df_raw = load_features(feature_parquet)
    df_imp = impute_missing(df_raw)
    df_scaled, scaler = normalise(df_imp)

    # Locate the lookback window ending at start_date
    if isinstance(start_date, str):
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()

    end_context = pd.Timestamp(start_date) - pd.Timedelta(days=1)
    context = df_scaled[df_scaled.index <= end_context].tail(lookback_days)

    if len(context) < lookback_days:
        raise ValueError(
            f"Insufficient data before {start_date}: "
            f"need {lookback_days} days, found {len(context)}. "
            "Extend your training date range or choose a later start_date."
        )

    # Build input tensor: shape (1, lookback, n_features)
    X = context.values[np.newaxis, :, :].astype(np.float32)

    # Inference
    if pipeline is None:
        pipeline = load_pipeline()

    ensemble = pipeline["ensemble"]
    y_scaled = ensemble.predict(X, forecast_days=forecast_days)  # (1, forecast_days, n_targets)

    # Inverse-transform predictions back to physical units
    n_all_features = scaler.n_features_in_
    all_cols = list(df_raw.columns)
    target_idx = [all_cols.index(c) for c in target_cols if c in all_cols]

    raw_preds = y_scaled[0]  # (forecast_days, n_targets)
    out_rows = []
    for d in range(forecast_days):
        tmp = np.zeros((1, n_all_features))
        for i, t_idx in enumerate(target_idx):
            tmp[0, t_idx] = raw_preds[d, i]
        inv = scaler.inverse_transform(tmp)[0]
        row = {col: inv[all_cols.index(col)] for col in target_cols if col in all_cols}
        out_rows.append(row)

    forecast_dates = [
        pd.Timestamp(start_date) + pd.Timedelta(days=d)
        for d in range(forecast_days)
    ]
    result = pd.DataFrame(out_rows, index=forecast_dates)
    result.index.name = "date"
    return result


# ─────────────────────────────────────────────────────────
# Friendly console output
# ─────────────────────────────────────────────────────────

_UNIT_MAP = {
    "lst_day_celsius":          "°C",
    "lst_night_celsius":        "°C",
    "air_temp_850hpa":          "°C",
    "relative_humidity":        "%",
    "cloud_fraction":           "(0–1)",
    "cloud_optical_thickness":  "",
    "aerosol_optical_depth":    "",
    "storm_risk_index":         "(0–1)",
}

_RISK_EMOJI = {
    (0.0, 0.2): "🟢 Low",
    (0.2, 0.4): "🟡 Moderate",
    (0.4, 0.6): "🟠 Elevated",
    (0.6, 0.8): "🔴 High",
    (0.8, 1.1): "🆘 Severe",
}


def _risk_label(val: float) -> str:
    for (lo, hi), label in _RISK_EMOJI.items():
        if lo <= val < hi:
            return label
    return str(round(val, 3))


def format_forecast(forecast_df: pd.DataFrame) -> str:
    """
    Return a nicely formatted forecast table as a string.

    Parameters
    ----------
    forecast_df : output of predict_weather()
    """
    lines = [
        "",
        "═" * 65,
        "  📡  SATELLITE WEATHER FORECAST  |  NASA MODIS/Aqua-Terra",
        "═" * 65,
    ]

    for dt, row in forecast_df.iterrows():
        day_str = pd.Timestamp(dt).strftime("%a %d %b %Y")
        lines.append(f"\n  📅  {day_str}")
        lines.append("  " + "─" * 55)

        for col, val in row.items():
            unit = _UNIT_MAP.get(col, "")
            label = col.replace("_", " ").title()
            if col == "storm_risk_index":
                display = _risk_label(val)
            elif col in ("cloud_fraction",):
                display = f"{val:.2f} ({val*100:.0f}% cloud cover)"
            else:
                display = f"{val:.2f} {unit}".strip()
            lines.append(f"    {label:<32} {display}")

    lines.append("")
    lines.append("═" * 65)
    return "\n".join(lines)
