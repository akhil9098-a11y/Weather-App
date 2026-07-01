"""
weather_ai/src/config.py
========================
Central configuration for the satellite weather prediction pipeline.
Edit these values to customize region, dates, and model behaviour.
"""

# ─────────────────────────────────────────────
# Geographic Region of Interest
# ─────────────────────────────────────────────
# Bounding box: (west_lon, south_lat, east_lon, north_lat)
# Default: Indian Subcontinent
BOUNDING_BOX = (68.0, 8.0, 97.5, 37.0)

# Human-readable label for plots / filenames
REGION_NAME = "South_Asia"

# ─────────────────────────────────────────────
# Training & Validation Date Range
# ─────────────────────────────────────────────
TRAIN_START = "2022-01-01"
TRAIN_END   = "2023-12-31"
VAL_START   = "2024-01-01"
VAL_END     = "2024-06-30"

# ─────────────────────────────────────────────
# MODIS Product Configuration
# ─────────────────────────────────────────────
MODIS_PRODUCTS = {
    "LST_day":   {"short_name": "MOD11A1",  "version": "006"},   # Land Surface Temp (Terra)
    "LST_aqua":  {"short_name": "MYD11A1",  "version": "006"},   # Land Surface Temp (Aqua)
    "atm_prof":  {"short_name": "MOD07_L2", "version": "006"},   # Atmospheric Profile
    "cloud":     {"short_name": "MOD06_L2", "version": "006"},   # Cloud Properties
    "aerosol":   {"short_name": "MOD04_L2", "version": "006"},   # Aerosol Optical Depth
}

# Maximum number of granules to download per product per query
MAX_GRANULES_PER_QUERY = 10

# ─────────────────────────────────────────────
# Feature Engineering
# ─────────────────────────────────────────────
# MODIS scale factors / fill values
LST_SCALE_FACTOR  = 0.02       # MOD11A1 LST DN → Kelvin
LST_FILL_VALUE    = 0          # 0 → missing in MOD11A1
KELVIN_OFFSET     = 273.15     # Kelvin → Celsius

# Target features extracted per day
FEATURE_COLUMNS = [
    "lst_day_celsius",          # Land Surface Temp (day overpass)
    "lst_night_celsius",        # Land Surface Temp (night overpass)
    "air_temp_850hpa",          # Air temperature at 850 hPa
    "relative_humidity",        # Relative humidity (%)
    "cloud_fraction",           # Cloud cover 0–1
    "cloud_optical_thickness",  # Cloud optical depth
    "aerosol_optical_depth",    # Aerosol proxy for precipitation
    "storm_risk_index",         # Derived composite (0–1)
]

# Target variables the model predicts
TARGET_COLUMNS = [
    "lst_day_celsius",
    "air_temp_850hpa",
    "relative_humidity",
    "cloud_fraction",
    "aerosol_optical_depth",
    "storm_risk_index",
]

# ─────────────────────────────────────────────
# Time-Series Windowing
# ─────────────────────────────────────────────
LOOKBACK_DAYS   = 30   # How many past days the model sees
FORECAST_DAYS   = 7    # How many future days the model predicts

# ─────────────────────────────────────────────
# XGBoost Hyperparameters
# ─────────────────────────────────────────────
XGB_PARAMS = {
    "n_estimators":    500,
    "max_depth":       6,
    "learning_rate":   0.05,
    "subsample":       0.8,
    "colsample_bytree": 0.8,
    "reg_alpha":       0.1,
    "reg_lambda":      1.0,
    "random_state":    42,
    "n_jobs":          -1,    # use all CPU cores
}

# ─────────────────────────────────────────────
# CNN-LSTM Hyperparameters (CPU-optimised)
# ─────────────────────────────────────────────
CNN_LSTM_CONFIG = {
    "conv_filters":    32,
    "conv_kernel":     3,
    "pool_size":       2,
    "lstm_units":      64,
    "dense_units":     64,
    "dropout_rate":    0.2,
    "batch_size":      32,
    "max_epochs":      100,
    "patience":        10,     # Early stopping patience
    "learning_rate":   1e-3,
}

# ─────────────────────────────────────────────
# Ensemble
# ─────────────────────────────────────────────
# Relative weight for each model when blending predictions
ENSEMBLE_WEIGHTS = {
    "xgboost":  0.6,
    "cnn_lstm": 0.4,
}

# ─────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────
import os
from pathlib import Path

# Project root = parent of src/
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR       = PROJECT_ROOT / "data"
RAW_DIR        = DATA_DIR / "raw"
PROCESSED_DIR  = DATA_DIR / "processed"
CACHE_DIR      = DATA_DIR / "cache"
MODELS_DIR     = PROJECT_ROOT / "models"
CNN_LSTM_DIR   = MODELS_DIR / "cnn_lstm"
XGB_DIR        = MODELS_DIR / "xgboost"

# Auto-create directories
for _d in [RAW_DIR, PROCESSED_DIR, CACHE_DIR, CNN_LSTM_DIR, XGB_DIR]:
    _d.mkdir(parents=True, exist_ok=True)
