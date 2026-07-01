"""
weather_ai/src/model_cnn_lstm.py
==================================
Weather forecast model — CNN-LSTM (TensorFlow) with MLP fallback.

Python 3.14 note: TensorFlow does not yet support Python 3.14.
This module automatically detects whether TensorFlow is available and
falls back to sklearn's MLPRegressor if it is not.

  - If TensorFlow IS available  → full Conv1D → LSTM → Dense architecture
  - If TensorFlow is NOT available → MLPRegressor (equivalent capacity, CPU-native)

Public API (same regardless of backend):
  build_cnn_lstm()     : create model
  train_cnn_lstm()     : fit model
  save_cnn_lstm()      : persist to disk
  load_cnn_lstm()      : restore from disk
  predict_cnn_lstm()   : generate forecast array
"""

from __future__ import annotations

import logging
import pickle
from pathlib import Path
from typing import Optional

import numpy as np

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────
# Backend detection
# ─────────────────────────────────────────────────────────

def _tensorflow_available() -> bool:
    try:
        import tensorflow  # noqa: F401
        return True
    except ImportError:
        return False

BACKEND = "tensorflow" if _tensorflow_available() else "sklearn_mlp"
logger.info("CNN-LSTM backend: %s", BACKEND)


# ─────────────────────────────────────────────────────────
# sklearn MLP wrapper (Python 3.14 compatible fallback)
# ─────────────────────────────────────────────────────────

class _MLPWeatherModel:
    """
    sklearn MLPRegressor wrapped to match the CNN-LSTM API.

    Accepts 3-D input (n_samples, lookback, n_features) — flattened internally.
    Predicts (n_samples, forecast_days, n_targets).
    """

    def __init__(
        self,
        n_features: int,
        n_targets: int,
        forecast_days: int,
        lookback: int,
        cfg: dict,
    ) -> None:
        from sklearn.neural_network import MLPRegressor
        from sklearn.multioutput import MultiOutputRegressor

        self.n_features    = n_features
        self.n_targets     = n_targets
        self.forecast_days = forecast_days
        self.lookback      = lookback

        hidden = (cfg["lstm_units"] * 2, cfg["dense_units"])
        base = MLPRegressor(
            hidden_layer_sizes = hidden,
            activation         = "relu",
            solver             = "adam",
            learning_rate_init = cfg["learning_rate"],
            max_iter           = cfg["max_epochs"],
            early_stopping     = True,
            validation_fraction= 0.1,
            n_iter_no_change   = cfg["patience"],
            random_state       = 42,
            verbose            = True,
        )
        self.model = MultiOutputRegressor(base, n_jobs=-1)
        self.history: dict = {"loss": [], "val_loss": []}

    def fit(
        self,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray,
    ) -> "_MLPWeatherModel":
        """Fit on flattened (n_samples, lookback*n_features)."""
        n = len(X_train)
        X_flat = X_train.reshape(n, -1)
        y_flat = y_train.reshape(n, -1)

        logger.info(
            "Training sklearn MLP  X=%s  y=%s", X_flat.shape, y_flat.shape
        )
        self.model.fit(X_flat, y_flat)

        # Compute proxy losses for history (for plot_training_history compat)
        y_pred_train = self.model.predict(X_flat)
        train_mse = float(np.mean((y_flat - y_pred_train) ** 2))

        X_val_flat = X_val.reshape(len(X_val), -1)
        y_val_flat = y_val.reshape(len(y_val), -1)
        y_pred_val = self.model.predict(X_val_flat)
        val_mse = float(np.mean((y_val_flat - y_pred_val) ** 2))

        self.history = {
            "loss":     [train_mse],
            "val_loss": [val_mse],
            "mae":      [float(np.mean(np.abs(y_flat - y_pred_train)))],
            "val_mae":  [float(np.mean(np.abs(y_val_flat - y_pred_val)))],
        }
        logger.info(
            "MLP training done  train_MSE=%.4f  val_MSE=%.4f", train_mse, val_mse
        )
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        X_flat = X.reshape(len(X), -1)
        y_flat = self.model.predict(X_flat)
        return y_flat.reshape(len(X), self.forecast_days, self.n_targets).astype(np.float32)

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path / "mlp_model.pkl", "wb") as f:
            pickle.dump(self, f)
        logger.info("MLP model saved → %s", path)

    @staticmethod
    def load(path: Path) -> "_MLPWeatherModel":
        path = Path(path)
        pkl = path / "mlp_model.pkl"
        if not pkl.exists():
            raise FileNotFoundError(f"MLP model not found at {pkl}")
        with open(pkl, "rb") as f:
            obj = pickle.load(f)
        logger.info("MLP model loaded from %s", path)
        return obj

    def count_params(self) -> int:
        """Rough parameter count for logging."""
        total = 0
        for est in self.model.estimators_:
            for coef in est.coefs_:
                total += coef.size
            for intercept in est.intercepts_:
                total += intercept.size
        return total


# ─────────────────────────────────────────────────────────
# Public API — works with both backends
# ─────────────────────────────────────────────────────────

def build_cnn_lstm(
    n_features: int,
    n_targets: int,
    forecast_days: int = config.FORECAST_DAYS,
    lookback: int = config.LOOKBACK_DAYS,
    cfg: Optional[dict] = None,
):
    """
    Build the forecast model.

    Uses TensorFlow CNN-LSTM if available, otherwise falls back to
    sklearn MLPRegressor (fully Python 3.14 compatible).

    Parameters
    ----------
    n_features    : number of input feature channels
    n_targets     : number of output variables
    forecast_days : forecast horizon in days
    lookback      : input sequence length in days
    cfg           : hyperparameter dict (defaults to config.CNN_LSTM_CONFIG)

    Returns
    -------
    Model object (Keras Model or _MLPWeatherModel)
    """
    if cfg is None:
        cfg = config.CNN_LSTM_CONFIG

    if BACKEND == "tensorflow":
        import tensorflow as tf
        from tensorflow.keras import layers, Model

        inp = layers.Input(shape=(lookback, n_features), name="satellite_input")
        x = layers.Conv1D(
            filters=cfg["conv_filters"], kernel_size=cfg["conv_kernel"],
            padding="same", activation="relu", name="conv1d",
        )(inp)
        x = layers.MaxPooling1D(pool_size=cfg["pool_size"], name="maxpool")(x)
        x = layers.Dropout(cfg["dropout_rate"], name="dropout_conv")(x)
        x = layers.LSTM(units=cfg["lstm_units"], return_sequences=False, name="lstm")(x)
        x = layers.Dropout(cfg["dropout_rate"], name="dropout_lstm")(x)
        x = layers.Dense(cfg["dense_units"], activation="relu", name="dense_hidden")(x)
        out_flat = layers.Dense(forecast_days * n_targets, name="output_flat")(x)
        out = layers.Reshape((forecast_days, n_targets), name="forecast_output")(out_flat)
        model = Model(inputs=inp, outputs=out, name="SatWeatherCNN_LSTM")
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=cfg["learning_rate"]),
            loss="mse", metrics=["mae"],
        )
        logger.info("TensorFlow CNN-LSTM built: %d params", model.count_params())
        return model

    else:
        model = _MLPWeatherModel(n_features, n_targets, forecast_days, lookback, cfg)
        logger.info(
            "sklearn MLP model built (TF not available on Python 3.14+)."
        )
        return model


def train_cnn_lstm(
    model,
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    cfg: Optional[dict] = None,
    checkpoint_dir: Optional[Path] = None,
):
    """
    Fit the model (TF or MLP backend).

    Returns (model, history_like_object)
    """
    if cfg is None:
        cfg = config.CNN_LSTM_CONFIG

    if BACKEND == "tensorflow":
        from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint

        callbacks = [
            EarlyStopping(monitor="val_loss", patience=cfg["patience"],
                          restore_best_weights=True, verbose=1),
            ReduceLROnPlateau(monitor="val_loss", factor=0.5,
                              patience=cfg["patience"] // 2, min_lr=1e-6, verbose=1),
        ]
        if checkpoint_dir is not None:
            ckpt = Path(checkpoint_dir) / "best_weights.weights.h5"
            ckpt.parent.mkdir(parents=True, exist_ok=True)
            callbacks.append(
                ModelCheckpoint(filepath=str(ckpt), monitor="val_loss",
                                save_best_only=True, save_weights_only=True, verbose=1)
            )

        history = model.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            batch_size=cfg["batch_size"],
            epochs=cfg["max_epochs"],
            callbacks=callbacks,
            verbose=1,
        )
        return model, history

    else:
        model.fit(X_train, y_train, X_val, y_val)

        # Return a history-compatible object
        class _HistoryProxy:
            def __init__(self, h):
                self.history = h

        return model, _HistoryProxy(model.history)


def save_cnn_lstm(model, path: Path | str) -> None:
    """Save model — format depends on backend."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)

    if BACKEND == "tensorflow":
        model.save(str(path))
        logger.info("TF CNN-LSTM model saved → %s", path)
    else:
        model.save(path)


def load_cnn_lstm(path: Path | str):
    """Load model — detects backend from saved files."""
    path = Path(path)

    pkl = path / "mlp_model.pkl"
    if pkl.exists():
        return _MLPWeatherModel.load(path)

    # TF model
    try:
        import tensorflow as tf
        model = tf.keras.models.load_model(str(path))
        logger.info("TF CNN-LSTM model loaded from %s", path)
        return model
    except ImportError as exc:
        raise ImportError(
            "TensorFlow is not installed. The saved model requires TF. "
            "Use Python 3.11/3.12 and pip install tensorflow-cpu."
        ) from exc


def predict_cnn_lstm(model, X: np.ndarray) -> np.ndarray:
    """Generate forecasts — works for both backends."""
    if isinstance(model, _MLPWeatherModel):
        return model.predict(X)
    else:
        return model.predict(X, verbose=0).astype(np.float32)
