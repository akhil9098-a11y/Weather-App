"""
weather_ai/src/preprocessing.py
=================================
Time-series preprocessing for the weather forecast pipeline.

Provides:
  - impute_missing()         : KNN imputation for gaps in satellite data
  - normalise()              : MinMax scale features + save scaler
  - inverse_normalise()      : Undo scaling for readable predictions
  - create_sequences()       : Sliding-window X/y tensors for LSTM
  - train_val_split()        : Walk-forward split (no data leakage)
  - load_features()          : Load Parquet feature file
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import KNNImputer
from sklearn.preprocessing import MinMaxScaler

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────
# I/O
# ─────────────────────────────────────────────────────────

def load_features(path: Path | str) -> pd.DataFrame:
    """
    Load the processed feature Parquet file produced by feature_extractor.

    Returns
    -------
    pd.DataFrame with DatetimeIndex
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Feature file not found: {path}\n"
            "Run Notebook 02 (feature engineering) first."
        )
    df = pd.read_parquet(path)
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)
    df = df.sort_index()
    logger.info("Loaded features: %d rows, %d cols", len(df), len(df.columns))
    return df


# ─────────────────────────────────────────────────────────
# Imputation
# ─────────────────────────────────────────────────────────

def impute_missing(
    df: pd.DataFrame,
    n_neighbors: int = 5,
) -> pd.DataFrame:
    """
    Fill missing values using KNN imputation (sklearn).

    KNN is preferred over simple forward-fill because satellite data often
    has multi-day gaps (cloudy/nighttime overpasses) that benefit from
    spatial neighbours in the feature space.

    Parameters
    ----------
    df          : DataFrame with possible NaN values
    n_neighbors : number of nearest neighbours for KNN imputer

    Returns
    -------
    DataFrame with no NaN values
    """
    imputer = KNNImputer(n_neighbors=n_neighbors)
    imputed = imputer.fit_transform(df.values)
    return pd.DataFrame(imputed, index=df.index, columns=df.columns)


# ─────────────────────────────────────────────────────────
# Normalisation
# ─────────────────────────────────────────────────────────

def normalise(
    df: pd.DataFrame,
    scaler: Optional[MinMaxScaler] = None,
    save_path: Optional[Path | str] = None,
) -> tuple[pd.DataFrame, MinMaxScaler]:
    """
    MinMax scale the feature DataFrame to [0, 1].

    Parameters
    ----------
    df        : raw feature DataFrame
    scaler    : pre-fitted scaler (if None a new one is fitted on df)
    save_path : if given, save the scaler to this path with joblib

    Returns
    -------
    (scaled_df, scaler)
    """
    if scaler is None:
        scaler = MinMaxScaler(feature_range=(0, 1))
        scaled = scaler.fit_transform(df.values)
        logger.info("Fitted new MinMaxScaler on %d samples", len(df))
    else:
        scaled = scaler.transform(df.values)

    scaled_df = pd.DataFrame(scaled, index=df.index, columns=df.columns)

    if save_path is not None:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(scaler, save_path)
        logger.info("Scaler saved to %s", save_path)

    return scaled_df, scaler


def inverse_normalise(
    scaled: np.ndarray,
    scaler: MinMaxScaler,
    feature_names: Optional[list[str]] = None,
) -> np.ndarray:
    """
    Invert MinMax scaling to recover original physical units.

    Parameters
    ----------
    scaled        : array of shape (n_samples, n_features)
    scaler        : fitted MinMaxScaler (same one used in normalise())
    feature_names : optional — only used for logging

    Returns
    -------
    ndarray in original units
    """
    return scaler.inverse_transform(scaled)


def load_scaler(path: Path | str) -> MinMaxScaler:
    """Load a saved scaler from disk."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Scaler not found at {path}")
    return joblib.load(path)


# ─────────────────────────────────────────────────────────
# Sliding-Window Sequence Builder
# ─────────────────────────────────────────────────────────

def create_sequences(
    df: pd.DataFrame,
    lookback: int = config.LOOKBACK_DAYS,
    forecast: int = config.FORECAST_DAYS,
    target_cols: Optional[list[str]] = None,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Convert a flat daily time-series DataFrame into overlapping
    (X, y) windows for supervised sequence learning.

    Parameters
    ----------
    df          : scaled feature DataFrame (rows = days, cols = features)
    lookback    : number of past days used as input (X window)
    forecast    : number of future days to predict (y window)
    target_cols : feature columns to predict; defaults to config.TARGET_COLUMNS

    Returns
    -------
    X : ndarray of shape (n_samples, lookback, n_features)
    y : ndarray of shape (n_samples, forecast, n_targets)
    """
    if target_cols is None:
        target_cols = config.TARGET_COLUMNS

    all_cols   = list(df.columns)
    target_idx = [all_cols.index(c) for c in target_cols if c in all_cols]

    values = df.values  # (n_days, n_features)
    n_days = len(values)
    min_len = lookback + forecast

    if n_days < min_len:
        raise ValueError(
            f"Not enough data: need ≥ {min_len} days, got {n_days}. "
            "Extend your training date range or reduce lookback/forecast."
        )

    X_list: list[np.ndarray] = []
    y_list: list[np.ndarray] = []

    for i in range(n_days - min_len + 1):
        X_window = values[i : i + lookback]                       # (lookback, n_feat)
        y_window = values[i + lookback : i + lookback + forecast]  # (forecast, n_feat)
        X_list.append(X_window)
        y_list.append(y_window[:, target_idx])

    X = np.array(X_list, dtype=np.float32)  # (n_samples, lookback, n_features)
    y = np.array(y_list, dtype=np.float32)  # (n_samples, forecast, n_targets)

    logger.info(
        "Created %d sequences  |  X: %s  |  y: %s",
        len(X), X.shape, y.shape,
    )
    return X, y


def flatten_y_for_xgb(y: np.ndarray) -> np.ndarray:
    """
    Flatten y from (n_samples, forecast_days, n_targets)
    to (n_samples, forecast_days * n_targets) for XGBoost MultiOutput.
    """
    return y.reshape(len(y), -1)


def unflatten_y_from_xgb(
    y_flat: np.ndarray,
    forecast_days: int = config.FORECAST_DAYS,
) -> np.ndarray:
    """
    Reshape XGBoost output back to (n_samples, forecast_days, n_targets).
    """
    n_samples = len(y_flat)
    n_targets = y_flat.shape[1] // forecast_days
    return y_flat.reshape(n_samples, forecast_days, n_targets)


# ─────────────────────────────────────────────────────────
# Walk-Forward Train/Val Split
# ─────────────────────────────────────────────────────────

def train_val_split(
    X: np.ndarray,
    y: np.ndarray,
    val_fraction: float = 0.15,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Chronological (walk-forward) train / validation split.

    The validation set is always the most recent val_fraction of samples.
    This prevents data leakage that would occur with random splits on
    time-series data.

    Parameters
    ----------
    X            : (n_samples, lookback, n_features)
    y            : (n_samples, forecast, n_targets)
    val_fraction : fraction of data reserved for validation (end of series)

    Returns
    -------
    X_train, X_val, y_train, y_val
    """
    n = len(X)
    split = int(n * (1 - val_fraction))

    X_train, X_val = X[:split], X[split:]
    y_train, y_val = y[:split], y[split:]

    logger.info(
        "Walk-forward split → train: %d samples | val: %d samples",
        len(X_train), len(X_val),
    )
    return X_train, X_val, y_train, y_val


# ─────────────────────────────────────────────────────────
# Full Pipeline Convenience Function
# ─────────────────────────────────────────────────────────

def prepare_data(
    feature_parquet: Path,
    scaler_path: Optional[Path] = None,
    val_fraction: float = 0.15,
) -> dict:
    """
    One-call preprocessing: load → impute → normalise → sequence → split.

    Returns
    -------
    dict with keys:
      X_train, X_val, y_train, y_val,
      X_flat_train, X_flat_val, y_flat_train, y_flat_val  (for XGBoost)
      scaler, feature_columns, target_columns
    """
    df = load_features(feature_parquet)
    df = impute_missing(df)
    df_scaled, scaler = normalise(df, save_path=scaler_path)

    X, y = create_sequences(df_scaled)
    X_train, X_val, y_train, y_val = train_val_split(X, y, val_fraction)

    # Flat versions for XGBoost
    X_flat_train = X_train.reshape(len(X_train), -1)
    X_flat_val   = X_val.reshape(len(X_val), -1)
    y_flat_train = flatten_y_for_xgb(y_train)
    y_flat_val   = flatten_y_for_xgb(y_val)

    return {
        "X_train":       X_train,
        "X_val":         X_val,
        "y_train":       y_train,
        "y_val":         y_val,
        "X_flat_train":  X_flat_train,
        "X_flat_val":    X_flat_val,
        "y_flat_train":  y_flat_train,
        "y_flat_val":    y_flat_val,
        "scaler":        scaler,
        "feature_columns": list(df.columns),
        "target_columns":  config.TARGET_COLUMNS,
    }
