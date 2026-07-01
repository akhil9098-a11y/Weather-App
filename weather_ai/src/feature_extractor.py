"""
weather_ai/src/feature_extractor.py
=====================================
Extract physically meaningful weather features from raw MODIS HDF data.

HDF4 files are read via rasterio/GDAL (no pyhdf required) — fully
compatible with Python 3.14.

Main entry point:
  build_feature_dataframe(raw_dir, output_parquet_path)
    → reads all downloaded HDF files
    → returns (and saves) a daily time-series DataFrame with columns
      defined in config.FEATURE_COLUMNS

Sub-functions are also importable individually for use in Notebook 02.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

try:
    from . import config
except ImportError:
    import config
try:
    from .data_loader import (
        list_local_files,
        read_hdf4_dataset,
        list_hdf4_datasets,
    )
except ImportError:
    from data_loader import (
        list_local_files,
        read_hdf4_dataset,
        list_hdf4_datasets,
    )

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────
# LST (Land Surface Temperature) — MOD11A1 / MYD11A1
# ─────────────────────────────────────────────────────────

_LST_DATASETS = {
    "day":   "LST_Day_1km",
    "night": "LST_Night_1km",
    "qa_day":   "QC_Day",
    "qa_night": "QC_Night",
}


def extract_lst(filepath: Path) -> dict[str, float]:
    """
    Extract spatially-averaged LST day/night from one MOD11A1 HDF4 tile.

    Returns dict with keys:
      lst_day_celsius, lst_night_celsius
    Both are NaN if extraction fails.
    """
    result: dict[str, float] = {
        "lst_day_celsius":   np.nan,
        "lst_night_celsius": np.nan,
    }

    try:
        available = list_hdf4_datasets(filepath)
    except Exception as exc:
        logger.warning("Cannot list datasets in %s: %s", filepath.name, exc)
        return result

    for key, ds_name in [("day", _LST_DATASETS["day"]), ("night", _LST_DATASETS["night"])]:
        if ds_name not in available:
            continue
        try:
            raw = read_hdf4_dataset(filepath, ds_name)
            # Apply scale factor and convert K → °C
            lst_k = raw.astype(np.float32) * config.LST_SCALE_FACTOR
            lst_k[raw == config.LST_FILL_VALUE] = np.nan
            lst_c = lst_k - config.KELVIN_OFFSET
            valid = lst_c[np.isfinite(lst_c)]
            if valid.size > 0:
                result[f"lst_{key}_celsius"] = float(np.nanmean(valid))
        except Exception as exc:
            logger.warning("Error extracting %s from %s: %s", ds_name, filepath.name, exc)

    return result


# ─────────────────────────────────────────────────────────
# Atmospheric Profile — MOD07_L2
# ─────────────────────────────────────────────────────────

def extract_atm_profile(filepath: Path) -> dict[str, float]:
    """
    Extract air temperature (850 hPa level) and relative humidity
    from a MOD07_L2 HDF4 file.

    Returns dict with keys:
      air_temp_850hpa, relative_humidity
    """
    result: dict[str, float] = {
        "air_temp_850hpa": np.nan,
        "relative_humidity": np.nan,
    }

    try:
        available = list_hdf4_datasets(filepath)
    except Exception as exc:
        logger.warning("Cannot list datasets in %s: %s", filepath.name, exc)
        return result

    # --- Air temperature at 850 hPa ---
    # MOD07_L2 stores Retrieved_Temperature_Profile (20 pressure levels)
    # 850 hPa is approximately index 13 in the standard 20-level array
    ATM_T_LEVEL_IDX = 13  # ~850 hPa

    if "Retrieved_Temperature_Profile" in available:
        try:
            raw_t = read_hdf4_dataset(filepath, "Retrieved_Temperature_Profile")
            # Shape: (20, nlines, nelems)  — select 850 hPa level
            if raw_t.ndim == 3:
                layer = raw_t[ATM_T_LEVEL_IDX].astype(np.float32)
            else:
                layer = raw_t.astype(np.float32)

            scale = 0.01      # typical MOD07 scale factor for temp (K)
            fill  = -32768
            layer[layer == fill] = np.nan
            layer_k = layer * scale
            layer_c = layer_k - config.KELVIN_OFFSET
            valid = layer_c[np.isfinite(layer_c)]
            if valid.size > 0:
                result["air_temp_850hpa"] = float(np.nanmean(valid))
        except Exception as exc:
            logger.warning("air_temp error in %s: %s", filepath.name, exc)

    # --- Relative Humidity ---
    if "Retrieved_Moisture_Profile" in available:
        try:
            raw_rh = read_hdf4_dataset(filepath, "Retrieved_Moisture_Profile")
            # Select 850 hPa level (same index)
            if raw_rh.ndim == 3:
                layer = raw_rh[ATM_T_LEVEL_IDX].astype(np.float32)
            else:
                layer = raw_rh.astype(np.float32)

            fill = -32768
            layer[layer == fill] = np.nan
            valid = layer[np.isfinite(layer)]
            if valid.size > 0:
                result["relative_humidity"] = float(np.nanmean(valid))
        except Exception as exc:
            logger.warning("humidity error in %s: %s", filepath.name, exc)

    return result


# ─────────────────────────────────────────────────────────
# Cloud Properties — MOD06_L2
# ─────────────────────────────────────────────────────────

def extract_cloud(filepath: Path) -> dict[str, float]:
    """
    Extract cloud fraction and cloud optical thickness from MOD06_L2.

    Returns dict with keys:
      cloud_fraction, cloud_optical_thickness
    """
    result: dict[str, float] = {
        "cloud_fraction":          np.nan,
        "cloud_optical_thickness": np.nan,
    }

    try:
        available = list_hdf4_datasets(filepath)
    except Exception as exc:
        logger.warning("Cannot list datasets in %s: %s", filepath.name, exc)
        return result

    # Cloud Fraction (1km or 5km)
    for ds_name in ["Cloud_Fraction", "Cloud_Fraction_Day", "Cloud_Fraction_1km"]:
        if ds_name in available:
            try:
                raw = read_hdf4_dataset(filepath, ds_name).astype(np.float32)
                fill = -9999.0
                raw[raw == fill] = np.nan
                # MOD06 cloud fraction scale: 0.009999999776482582
                raw *= 0.01
                valid = raw[np.isfinite(raw)]
                if valid.size > 0:
                    result["cloud_fraction"] = float(np.nanmean(np.clip(valid, 0.0, 1.0)))
                break
            except Exception as exc:
                logger.warning("cloud_fraction error: %s", exc)

    # Cloud Optical Thickness
    for ds_name in ["Cloud_Optical_Thickness", "Cloud_Optical_Thickness_PCL"]:
        if ds_name in available:
            try:
                raw = read_hdf4_dataset(filepath, ds_name).astype(np.float32)
                fill = -9999.0
                raw[raw == fill] = np.nan
                raw *= 0.01  # scale factor
                valid = raw[np.isfinite(raw) & (raw >= 0)]
                if valid.size > 0:
                    result["cloud_optical_thickness"] = float(np.nanmean(valid))
                break
            except Exception as exc:
                logger.warning("cloud_opt_thick error: %s", exc)

    return result


# ─────────────────────────────────────────────────────────
# Aerosol Optical Depth — MOD04_L2
# ─────────────────────────────────────────────────────────

def extract_aerosol(filepath: Path) -> dict[str, float]:
    """
    Extract Aerosol Optical Depth (AOD at 0.55 μm) from MOD04_L2.

    AOD is a proxy for haze/smoke/dust and correlates with precipitation
    potential under certain atmospheric conditions.

    Returns dict with key: aerosol_optical_depth
    """
    result: dict[str, float] = {
        "aerosol_optical_depth": np.nan,
    }

    try:
        available = list_hdf4_datasets(filepath)
    except Exception as exc:
        logger.warning("Cannot list datasets in %s: %s", filepath.name, exc)
        return result

    for ds_name in [
        "AOD_550_Dark_Target_Deep_Blue_Combined",
        "Optical_Depth_Land_And_Ocean",
        "Deep_Blue_Aerosol_Optical_Depth_550_Land",
    ]:
        if ds_name in available:
            try:
                raw = read_hdf4_dataset(filepath, ds_name).astype(np.float32)
                fill = -9999.0
                raw[raw == fill] = np.nan
                raw *= 0.001  # standard MOD04 scale factor
                valid = raw[np.isfinite(raw) & (raw >= 0)]
                if valid.size > 0:
                    result["aerosol_optical_depth"] = float(np.nanmean(valid))
                break
            except Exception as exc:
                logger.warning("aerosol error: %s", exc)

    return result


# ─────────────────────────────────────────────────────────
# Storm Risk Index (derived)
# ─────────────────────────────────────────────────────────

def compute_storm_risk(
    cloud_fraction: float,
    cloud_optical_thickness: float,
    relative_humidity: float,
    aerosol_optical_depth: float,
) -> float:
    """
    Heuristic storm risk index (0–1) derived from observable satellite features.

    Formula inspired by convective instability proxies:
      - High cloud fraction + thick clouds → convective potential
      - High humidity → moisture availability
      - High AOD → pre-storm aerosol loading

    Parameters can be NaN — the function handles missing data gracefully.
    """
    weights   = np.array([0.35, 0.30, 0.25, 0.10])
    values    = np.array([cloud_fraction, cloud_optical_thickness / 40.0,
                          relative_humidity / 100.0, aerosol_optical_depth / 2.0])

    # Replace NaN with 0 and adjust weight sum
    mask = np.isfinite(values)
    if mask.sum() == 0:
        return np.nan

    values_clean = np.where(mask, values, 0.0)
    weight_sum   = weights[mask].sum()
    raw_index    = np.dot(weights, values_clean) / weight_sum

    return float(np.clip(raw_index, 0.0, 1.0))


# ─────────────────────────────────────────────────────────
# Parse date from MODIS filename
# ─────────────────────────────────────────────────────────

def _parse_modis_date(filename: str) -> Optional[pd.Timestamp]:
    """
    Extract observation date from MODIS filename convention:
      MOD11A1.AYYYYDDD.h??v??.006.*.hdf
      where YYYY = year, DDD = day-of-year (Julian day)
    """
    import re
    match = re.search(r"\.A(\d{4})(\d{3})\.", filename)
    if match:
        year = int(match.group(1))
        doy  = int(match.group(2))
        return pd.Timestamp(year=year, month=1, day=1) + pd.Timedelta(days=doy - 1)
    return None


# ─────────────────────────────────────────────────────────
# Master builder
# ─────────────────────────────────────────────────────────

def build_feature_dataframe(
    raw_dir: Path | str = config.RAW_DIR,
    output_path: Optional[Path | str] = None,
) -> pd.DataFrame:
    """
    Scan all downloaded MODIS HDF files in raw_dir and build a daily
    feature DataFrame.

    Parameters
    ----------
    raw_dir     : directory containing downloaded HDF files
    output_path : if given, save the DataFrame as Parquet to this path

    Returns
    -------
    pd.DataFrame with DatetimeIndex and columns = config.FEATURE_COLUMNS
    """
    raw_dir = Path(raw_dir)
    records: list[dict] = []

    hdf_files = list_local_files(raw_dir, "*.hdf")
    if not hdf_files:
        logger.warning("No HDF files found in %s", raw_dir)
        return pd.DataFrame()

    logger.info("Processing %d HDF files …", len(hdf_files))

    for filepath in hdf_files:
        obs_date = _parse_modis_date(filepath.name)
        if obs_date is None:
            logger.debug("Cannot parse date from %s — skipping", filepath.name)
            continue

        record: dict = {"date": obs_date}

        fname = filepath.name.upper()

        # Route to appropriate extractor by product name
        if "MOD11A1" in fname or "MYD11A1" in fname:
            record.update(extract_lst(filepath))
        elif "MOD07_L2" in fname:
            record.update(extract_atm_profile(filepath))
        elif "MOD06_L2" in fname:
            record.update(extract_cloud(filepath))
        elif "MOD04_L2" in fname:
            record.update(extract_aerosol(filepath))

        records.append(record)

    if not records:
        logger.error("No records extracted — check your HDF files.")
        return pd.DataFrame()

    # Merge records by date (multiple products may share the same date)
    df = pd.DataFrame(records).set_index("date").sort_index()
    df = df.groupby(level=0).first()  # take first value per date if duplicates

    # Compute storm risk index
    df["storm_risk_index"] = df.apply(
        lambda row: compute_storm_risk(
            row.get("cloud_fraction", np.nan),
            row.get("cloud_optical_thickness", np.nan),
            row.get("relative_humidity", np.nan),
            row.get("aerosol_optical_depth", np.nan),
        ),
        axis=1,
    )

    # Ensure all feature columns exist (fill missing ones with NaN)
    for col in config.FEATURE_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan

    df = df[config.FEATURE_COLUMNS]

    logger.info(
        "Feature DataFrame ready: %d rows × %d cols  (%s → %s)",
        len(df), len(df.columns),
        df.index.min().date() if not df.empty else "—",
        df.index.max().date() if not df.empty else "—",
    )

    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(output_path)
        logger.info("Saved feature DataFrame to %s", output_path)

    return df
