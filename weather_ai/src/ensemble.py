"""
weather_ai/src/ensemble.py
============================
Weighted ensemble combiner for XGBoost + CNN-LSTM forecasts.

Supports:
  - Fixed weighted average (default from config.ENSEMBLE_WEIGHTS)
  - Dynamic weight optimisation on validation data (least-squares)

Public API:
  ensemble_predict()          : blend two forecast arrays
  optimise_weights()          : find optimal weights on validation set
  EnsemblePredictor           : stateful wrapper around both models
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import numpy as np
from scipy.optimize import minimize

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────
# Core blending functions
# ─────────────────────────────────────────────────────────

def ensemble_predict(
    y_xgb: np.ndarray,
    y_lstm: np.ndarray,
    w_xgb: float = config.ENSEMBLE_WEIGHTS["xgboost"],
    w_lstm: float = config.ENSEMBLE_WEIGHTS["cnn_lstm"],
) -> np.ndarray:
    """
    Weighted average of XGBoost and CNN-LSTM forecasts.

    Parameters
    ----------
    y_xgb  : XGBoost predictions  (n_samples, forecast_days, n_targets)
    y_lstm : CNN-LSTM predictions  (n_samples, forecast_days, n_targets)
    w_xgb  : weight for XGBoost output (0–1)
    w_lstm : weight for CNN-LSTM output (0–1)

    Returns
    -------
    Blended array of same shape as inputs
    """
    # Normalise weights so they sum to 1
    total = w_xgb + w_lstm
    w_xgb  = w_xgb  / total
    w_lstm = w_lstm / total

    blended = w_xgb * y_xgb + w_lstm * y_lstm
    return blended.astype(np.float32)


def optimise_weights(
    y_xgb_val: np.ndarray,
    y_lstm_val: np.ndarray,
    y_true_val: np.ndarray,
) -> tuple[float, float]:
    """
    Find optimal (w_xgb, w_lstm) that minimise validation MSE.

    Uses scipy.optimize.minimize with a simplex constraint w_xgb + w_lstm = 1.

    Parameters
    ----------
    y_xgb_val  : XGBoost val predictions  (n, forecast_days, n_targets)
    y_lstm_val : CNN-LSTM val predictions  (n, forecast_days, n_targets)
    y_true_val : Ground truth              (n, forecast_days, n_targets)

    Returns
    -------
    (w_xgb, w_lstm) — optimised weights that sum to 1
    """
    def _mse(w: np.ndarray) -> float:
        w1, w2 = w[0], 1.0 - w[0]
        blended = w1 * y_xgb_val + w2 * y_lstm_val
        return float(np.mean((blended - y_true_val) ** 2))

    result = minimize(
        _mse,
        x0     = np.array([config.ENSEMBLE_WEIGHTS["xgboost"]]),
        bounds = [(0.0, 1.0)],
        method = "L-BFGS-B",
    )

    w_xgb  = float(np.clip(result.x[0], 0.0, 1.0))
    w_lstm = 1.0 - w_xgb

    logger.info(
        "Optimised ensemble weights → XGBoost: %.3f | CNN-LSTM: %.3f  (val MSE: %.4f)",
        w_xgb, w_lstm, result.fun,
    )
    return w_xgb, w_lstm


# ─────────────────────────────────────────────────────────
# Stateful Ensemble Predictor
# ─────────────────────────────────────────────────────────

class EnsemblePredictor:
    """
    Loads both saved models and produces blended forecasts.

    Parameters
    ----------
    xgb_path      : path to saved XGBoost joblib file
    cnn_lstm_path : path to saved Keras model directory
    w_xgb         : XGBoost weight (default from config)
    w_lstm        : CNN-LSTM weight (default from config)
    """

    def __init__(
        self,
        xgb_path: Path | str,
        cnn_lstm_path: Path | str,
        w_xgb: float  = config.ENSEMBLE_WEIGHTS["xgboost"],
        w_lstm: float = config.ENSEMBLE_WEIGHTS["cnn_lstm"],
    ) -> None:
        try:
            from .model_xgboost import load_xgb
        except ImportError:
            from model_xgboost import load_xgb
        try:
            from .model_cnn_lstm import load_cnn_lstm
        except ImportError:
            from model_cnn_lstm import load_cnn_lstm

        self.xgb_model  = load_xgb(xgb_path)
        self.lstm_model = load_cnn_lstm(cnn_lstm_path)
        self.w_xgb  = w_xgb
        self.w_lstm = w_lstm
        logger.info(
            "EnsemblePredictor ready  XGB=%.2f  LSTM=%.2f",
            w_xgb, w_lstm,
        )

    def predict(
        self,
        X_3d: np.ndarray,
        forecast_days: int = config.FORECAST_DAYS,
    ) -> np.ndarray:
        """
        Produce an ensemble forecast.

        Parameters
        ----------
        X_3d         : (n_samples, lookback, n_features)  — scaled
        forecast_days: target horizon

        Returns
        -------
        (n_samples, forecast_days, n_targets)
        """
        try:
            from .model_xgboost import predict_xgb
        except ImportError:
            from model_xgboost import predict_xgb
        try:
            from .model_cnn_lstm import predict_cnn_lstm
        except ImportError:
            from model_cnn_lstm import predict_cnn_lstm

        # XGBoost expects 2-D input
        X_2d = X_3d.reshape(len(X_3d), -1)

        y_xgb  = predict_xgb(self.xgb_model, X_2d, forecast_days=forecast_days)
        y_lstm = predict_cnn_lstm(self.lstm_model, X_3d)

        return ensemble_predict(y_xgb, y_lstm, self.w_xgb, self.w_lstm)

    def update_weights(self, w_xgb: float, w_lstm: float) -> None:
        """Update ensemble weights (e.g. after optimise_weights())."""
        self.w_xgb  = w_xgb
        self.w_lstm = w_lstm
        logger.info("Ensemble weights updated → XGB=%.3f  LSTM=%.3f", w_xgb, w_lstm)
