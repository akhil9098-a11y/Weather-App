"""
weather_ai/src/model_xgboost.py
================================
XGBoost multi-output weather forecast model.

The model uses a MultiOutputRegressor wrapping XGBRegressor to predict
all target variables across all forecast days in a single training call.

Public API:
  build_xgb_model()       : create model with config hyperparameters
  train_xgb()             : fit + optionally cross-validate
  save_xgb()              : persist model to disk
  load_xgb()              : restore model from disk
  predict_xgb()           : generate forecast array
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
from sklearn.multioutput import MultiOutputRegressor
from xgboost import XGBRegressor

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────
# Build
# ─────────────────────────────────────────────────────────

def build_xgb_model(params: Optional[dict] = None) -> MultiOutputRegressor:
    """
    Instantiate a MultiOutputRegressor wrapping XGBRegressor.

    Parameters
    ----------
    params : XGBoost hyperparameter dict (defaults to config.XGB_PARAMS)

    Returns
    -------
    Unfitted MultiOutputRegressor
    """
    if params is None:
        params = config.XGB_PARAMS.copy()

    base = XGBRegressor(
        n_estimators    = params.get("n_estimators", 500),
        max_depth       = params.get("max_depth", 6),
        learning_rate   = params.get("learning_rate", 0.05),
        subsample       = params.get("subsample", 0.8),
        colsample_bytree= params.get("colsample_bytree", 0.8),
        reg_alpha       = params.get("reg_alpha", 0.1),
        reg_lambda      = params.get("reg_lambda", 1.0),
        random_state    = params.get("random_state", 42),
        n_jobs          = params.get("n_jobs", -1),
        verbosity       = 0,
        tree_method     = "hist",   # CPU-optimised histogram method
    )

    model = MultiOutputRegressor(base, n_jobs=1)
    logger.info("XGBoost MultiOutputRegressor ready  (%d estimators)", params.get("n_estimators", 500))
    return model


# ─────────────────────────────────────────────────────────
# Train
# ─────────────────────────────────────────────────────────

def train_xgb(
    model: MultiOutputRegressor,
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: Optional[np.ndarray] = None,
    y_val: Optional[np.ndarray] = None,
) -> MultiOutputRegressor:
    """
    Fit the XGBoost model.

    Parameters
    ----------
    model   : from build_xgb_model()
    X_train : 2-D array (n_samples, n_lookback_features)
    y_train : 2-D array (n_samples, forecast_days * n_targets)
    X_val   : optional validation X (not used by XGB fit, for evaluation only)
    y_val   : optional validation y

    Returns
    -------
    Fitted model
    """
    logger.info("Training XGBoost on %d samples …", len(X_train))
    model.fit(X_train, y_train)
    logger.info("XGBoost training complete.")

    if X_val is not None and y_val is not None:
        y_pred = model.predict(X_val)
        mse = float(np.mean((y_val - y_pred) ** 2))
        rmse = float(np.sqrt(mse))
        logger.info("Validation RMSE (scaled): %.4f", rmse)

    return model


# ─────────────────────────────────────────────────────────
# Persist
# ─────────────────────────────────────────────────────────

def save_xgb(model: MultiOutputRegressor, path: Path | str) -> None:
    """Save model to disk using joblib."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    logger.info("XGBoost model saved → %s", path)


def load_xgb(path: Path | str) -> MultiOutputRegressor:
    """Load model from disk."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"XGBoost model not found at {path}")
    model = joblib.load(path)
    logger.info("XGBoost model loaded from %s", path)
    return model


# ─────────────────────────────────────────────────────────
# Predict
# ─────────────────────────────────────────────────────────

def predict_xgb(
    model: MultiOutputRegressor,
    X: np.ndarray,
    forecast_days: int = config.FORECAST_DAYS,
) -> np.ndarray:
    """
    Generate forecasts with the fitted XGBoost model.

    Parameters
    ----------
    model        : fitted MultiOutputRegressor
    X            : 2-D input (n_samples, n_lookback_features)
    forecast_days: number of forecast days (used to reshape output)

    Returns
    -------
    ndarray of shape (n_samples, forecast_days, n_targets)
    """
    y_flat = model.predict(X)   # (n_samples, forecast_days * n_targets)
    n_targets = y_flat.shape[1] // forecast_days
    return y_flat.reshape(len(y_flat), forecast_days, n_targets)


# ─────────────────────────────────────────────────────────
# Feature Importance
# ─────────────────────────────────────────────────────────

def get_feature_importances(
    model: MultiOutputRegressor,
    feature_names: Optional[list[str]] = None,
) -> list[np.ndarray]:
    """
    Extract feature importances from each estimator in the MultiOutputRegressor.

    Returns
    -------
    List of importance arrays, one per output (forecast_day × target_var).
    Each array has shape (n_features,).
    """
    importances = []
    for est in model.estimators_:
        importances.append(est.feature_importances_)

    if feature_names:
        logger.info(
            "Top-5 features (output 0): %s",
            sorted(zip(feature_names, importances[0]), key=lambda x: -x[1])[:5],
        )

    return importances
