"""
weather_ai/src/evaluation.py
==============================
Forecast evaluation metrics and visualisation utilities.

Provides:
  - compute_metrics()      : RMSE, MAE, R² per variable per forecast day
  - plot_forecast()        : actual vs predicted time-series plot
  - plot_error_heatmap()   : RMSE heatmap (day × variable)
  - plot_training_history(): Keras loss curves
  - plot_feature_importance(): XGBoost SHAP bar chart
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)

# Global aesthetics
plt.rcParams.update({
    "figure.facecolor": "#0f1117",
    "axes.facecolor":   "#1a1d27",
    "axes.edgecolor":   "#3d4166",
    "axes.labelcolor":  "#c8cde0",
    "text.color":       "#c8cde0",
    "xtick.color":      "#8890b0",
    "ytick.color":      "#8890b0",
    "grid.color":       "#2a2e45",
    "grid.alpha":       0.6,
    "font.family":      "DejaVu Sans",
    "axes.titlesize":   13,
    "axes.labelsize":   11,
})

_ACCENT_PALETTE = [
    "#4f9cf9",  # blue
    "#f97316",  # orange
    "#22d3ee",  # cyan
    "#a78bfa",  # purple
    "#34d399",  # green
    "#f472b6",  # pink
]


# ─────────────────────────────────────────────────────────
# Metrics
# ─────────────────────────────────────────────────────────

def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    target_names: Optional[list[str]] = None,
    forecast_days: int = config.FORECAST_DAYS,
) -> pd.DataFrame:
    """
    Compute RMSE, MAE, R² for each target variable at each forecast day.

    Parameters
    ----------
    y_true, y_pred : arrays of shape (n_samples, forecast_days, n_targets)
    target_names   : column labels for targets
    forecast_days  : number of days in the forecast window

    Returns
    -------
    pd.DataFrame with MultiIndex (day, variable) and columns [RMSE, MAE, R2]
    """
    if target_names is None:
        target_names = config.TARGET_COLUMNS

    n_targets = y_true.shape[2]
    records = []

    for d in range(forecast_days):
        for t, name in enumerate(target_names[:n_targets]):
            yt = y_true[:, d, t]
            yp = y_pred[:, d, t]
            records.append({
                "Day":     d + 1,
                "Variable": name,
                "RMSE":    float(np.sqrt(mean_squared_error(yt, yp))),
                "MAE":     float(mean_absolute_error(yt, yp)),
                "R2":      float(r2_score(yt, yp)),
            })

    df = pd.DataFrame(records).set_index(["Day", "Variable"])
    return df


# ─────────────────────────────────────────────────────────
# Plot: Forecast vs Actual
# ─────────────────────────────────────────────────────────

def plot_forecast(
    y_true: np.ndarray,
    y_pred_ensemble: np.ndarray,
    y_pred_xgb: Optional[np.ndarray] = None,
    y_pred_lstm: Optional[np.ndarray] = None,
    target_names: Optional[list[str]] = None,
    scaler=None,
    sample_idx: int = 0,
    save_path: Optional[Path] = None,
) -> plt.Figure:
    """
    Plot 7-day forecast vs ground truth for a single test sample.

    Parameters
    ----------
    y_true           : (n_samples, forecast_days, n_targets)
    y_pred_ensemble  : ensemble forecast array
    y_pred_xgb       : optional XGBoost-only forecast
    y_pred_lstm      : optional CNN-LSTM-only forecast
    target_names     : variable labels
    scaler           : MinMaxScaler to invert normalisation (optional)
    sample_idx       : which test sample to plot
    save_path        : if given, save figure to disk

    Returns
    -------
    matplotlib Figure
    """
    if target_names is None:
        target_names = config.TARGET_COLUMNS

    n_targets    = len(target_names)
    forecast_days = y_true.shape[1]
    days = list(range(1, forecast_days + 1))

    fig, axes = plt.subplots(
        n_targets, 1,
        figsize     = (12, 3.5 * n_targets),
        facecolor   = "#0f1117",
        sharex      = True,
    )
    if n_targets == 1:
        axes = [axes]

    fig.suptitle(
        f"📡 7-Day Satellite Weather Forecast  (sample #{sample_idx})",
        fontsize=16, color="#ffffff", fontweight="bold", y=0.98,
    )

    for i, (ax, name) in enumerate(zip(axes, target_names)):
        ax.set_facecolor("#1a1d27")

        def _get_row(arr):
            row = arr[sample_idx, :, i] if arr.ndim == 3 else arr[sample_idx, :]
            if scaler is not None:
                # Inverse-transform the single feature column
                tmp = np.zeros((len(row), scaler.n_features_in_))
                tmp[:, i] = row
                return scaler.inverse_transform(tmp)[:, i]
            return row

        ax.plot(days, _get_row(y_true),           color="#ffffff",       lw=2.5,  label="Actual",    zorder=5)
        ax.plot(days, _get_row(y_pred_ensemble),  color=_ACCENT_PALETTE[0], lw=2.5, ls="-",  label="Ensemble", zorder=4)
        if y_pred_xgb is not None:
            ax.plot(days, _get_row(y_pred_xgb),  color=_ACCENT_PALETTE[1], lw=1.5, ls="--", label="XGBoost",  alpha=0.8)
        if y_pred_lstm is not None:
            ax.plot(days, _get_row(y_pred_lstm), color=_ACCENT_PALETTE[2], lw=1.5, ls=":",  label="CNN-LSTM", alpha=0.8)

        ax.fill_between(
            days,
            _get_row(y_true),
            _get_row(y_pred_ensemble),
            alpha=0.15, color=_ACCENT_PALETTE[0],
        )
        ax.set_ylabel(name.replace("_", " ").title(), color="#c8cde0")
        ax.grid(True, alpha=0.4)
        ax.legend(loc="upper right", fontsize=8, framealpha=0.3)

    axes[-1].set_xlabel("Forecast Day", color="#c8cde0")
    axes[-1].xaxis.set_major_locator(mticker.MultipleLocator(1))

    plt.tight_layout(rect=[0, 0, 1, 0.97])

    if save_path is not None:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info("Forecast plot saved → %s", save_path)

    return fig


# ─────────────────────────────────────────────────────────
# Plot: RMSE Heatmap
# ─────────────────────────────────────────────────────────

def plot_error_heatmap(
    metrics_df: pd.DataFrame,
    metric: str = "RMSE",
    save_path: Optional[Path] = None,
) -> plt.Figure:
    """
    Heatmap of a chosen metric (RMSE / MAE / R2) over days × variables.

    Parameters
    ----------
    metrics_df : output of compute_metrics()
    metric     : column name ('RMSE', 'MAE', or 'R2')
    save_path  : optional save path
    """
    pivot = metrics_df[metric].unstack("Variable")

    fig, ax = plt.subplots(figsize=(max(8, len(pivot.columns) * 1.4), 5), facecolor="#0f1117")
    ax.set_facecolor("#1a1d27")

    cmap = "YlOrRd" if metric in ("RMSE", "MAE") else "RdYlGn"
    sns.heatmap(
        pivot,
        ax       = ax,
        cmap     = cmap,
        annot    = True,
        fmt      = ".3f",
        linewidths = 0.5,
        linecolor  = "#0f1117",
        cbar_kws   = {"shrink": 0.8, "label": metric},
    )
    ax.set_title(f"Forecast {metric} — Day vs Variable", color="#ffffff", fontsize=14, fontweight="bold")
    ax.set_xlabel("Predicted Variable", color="#c8cde0")
    ax.set_ylabel("Forecast Day", color="#c8cde0")

    plt.tight_layout()

    if save_path is not None:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info("Heatmap saved → %s", save_path)

    return fig


# ─────────────────────────────────────────────────────────
# Plot: Training History (Keras)
# ─────────────────────────────────────────────────────────

def plot_training_history(
    history: "tf.keras.callbacks.History",
    save_path: Optional[Path] = None,
) -> plt.Figure:
    """Plot CNN-LSTM training & validation loss curves."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), facecolor="#0f1117")
    fig.suptitle("CNN-LSTM Training History", color="#ffffff", fontsize=14, fontweight="bold")

    for ax, metric, label in zip(
        axes,
        ["loss", "mae"],
        ["MSE Loss", "MAE"],
    ):
        ax.set_facecolor("#1a1d27")
        ax.plot(history.history[metric],      color=_ACCENT_PALETTE[0], lw=2, label="Train")
        ax.plot(history.history[f"val_{metric}"], color=_ACCENT_PALETTE[1], lw=2, ls="--", label="Val")
        ax.set_title(label, color="#ffffff")
        ax.set_xlabel("Epoch", color="#c8cde0")
        ax.grid(True, alpha=0.4)
        ax.legend(fontsize=9, framealpha=0.3)

    plt.tight_layout()

    if save_path is not None:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info("Training history plot saved → %s", save_path)

    return fig


# ─────────────────────────────────────────────────────────
# Plot: Feature Importance (XGBoost)
# ─────────────────────────────────────────────────────────

def plot_feature_importance(
    importances: np.ndarray,
    feature_names: list[str],
    top_n: int = 15,
    title: str = "XGBoost Feature Importance (Output 0)",
    save_path: Optional[Path] = None,
) -> plt.Figure:
    """
    Horizontal bar chart of XGBoost feature importances.

    Parameters
    ----------
    importances   : 1-D importance array (from model_xgboost.get_feature_importances()[0])
    feature_names : list of feature name strings
    top_n         : show top N features
    """
    idx = np.argsort(importances)[-top_n:][::-1]
    names = [feature_names[i] for i in idx]
    vals  = importances[idx]

    fig, ax = plt.subplots(figsize=(10, max(4, top_n * 0.4)), facecolor="#0f1117")
    ax.set_facecolor("#1a1d27")

    bars = ax.barh(
        range(len(names)), vals[::-1],
        color=[_ACCENT_PALETTE[i % len(_ACCENT_PALETTE)] for i in range(len(names))],
        edgecolor="none",
        height=0.6,
    )
    ax.set_yticks(range(len(names)))
    ax.set_yticklabels([n.replace("_", " ").title() for n in names[::-1]], fontsize=9)
    ax.set_xlabel("Feature Importance", color="#c8cde0")
    ax.set_title(title, color="#ffffff", fontsize=13, fontweight="bold")
    ax.grid(True, axis="x", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()

    if save_path is not None:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info("Feature importance plot saved → %s", save_path)

    return fig
