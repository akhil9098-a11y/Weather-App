"""
weather_ai/src/data_loader.py
==============================
NASA Earthdata / MODIS data access utilities.

HDF4 reading uses rasterio (via its embedded GDAL driver) — no pyhdf needed.
HDF5 files are read with h5py as usual.

Provides:
  - authenticate()         : log in using .env credentials
  - search_modis()         : query available MODIS granules
  - download_modis()       : download HDF files to data/raw/
  - list_local_files()     : enumerate already-downloaded HDF files
  - read_hdf4_dataset()    : HDF4 field reader (via rasterio/GDAL)
  - list_hdf4_datasets()   : list all subdatasets in an HDF4 file
  - read_hdf5_dataset()    : HDF5 field reader (h5py)
  - list_hdf5_datasets()   : list all datasets in an HDF5 file
"""

from __future__ import annotations

import logging
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import numpy as np

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────
# Credential helpers
# ─────────────────────────────────────────────────────────

def _load_dotenv() -> None:
    """Load .env from project root if python-dotenv is available."""
    try:
        from dotenv import load_dotenv
        env_path = Path(__file__).resolve().parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)
            logger.info("Loaded .env from %s", env_path)
    except ImportError:
        pass


def authenticate() -> Any:
    """
    Authenticate with NASA Earthdata.

    Looks for credentials in (priority order):
      1. Environment variables: NASA_EARTHDATA_USERNAME / NASA_EARTHDATA_PASSWORD
      2. .env file in project root
      3. Interactive prompt (earthaccess fallback)

    Returns
    -------
    earthaccess Auth object
    """
    import earthaccess

    _load_dotenv()

    username = os.getenv("NASA_EARTHDATA_USERNAME")
    password = os.getenv("NASA_EARTHDATA_PASSWORD")

    if username and password:
        logger.info("Authenticating with NASA Earthdata (env credentials)…")
        auth = earthaccess.login(strategy="environment")
    else:
        logger.info("No env credentials found — falling back to interactive login.")
        auth = earthaccess.login(strategy="interactive", persist=True)

    return auth


# ─────────────────────────────────────────────────────────
# Search & Download
# ─────────────────────────────────────────────────────────

def search_modis(
    short_name: str,
    version: str,
    start_date: str | date,
    end_date: str | date,
    bounding_box: tuple[float, float, float, float],
    max_results: int = 10,
) -> list:
    """
    Search for MODIS granules on NASA CMR.

    Parameters
    ----------
    short_name    : MODIS product short name, e.g. 'MOD11A1'
    version       : product version, e.g. '006'
    start_date    : ISO date string or datetime.date
    end_date      : ISO date string or datetime.date
    bounding_box  : (west, south, east, north) in decimal degrees
    max_results   : maximum number of granules to return

    Returns
    -------
    List of earthaccess DataGranule objects
    """
    import earthaccess

    if isinstance(start_date, date):
        start_date = start_date.isoformat()
    if isinstance(end_date, date):
        end_date = end_date.isoformat()

    logger.info(
        "Searching %s v%s  [%s → %s]  bbox=%s",
        short_name, version, start_date, end_date, bounding_box,
    )

    results = earthaccess.search_data(
        short_name=short_name,
        version=version,
        bounding_box=bounding_box,
        temporal=(start_date, end_date),
        count=max_results,
    )

    logger.info("Found %d granule(s) for %s", len(results), short_name)
    return results


def download_modis(
    granules: list,
    dest_dir: Path | str,
) -> list[Path]:
    """
    Download granules to dest_dir.

    Parameters
    ----------
    granules : list of earthaccess DataGranule objects (from search_modis)
    dest_dir : local directory to save HDF files

    Returns
    -------
    List of local file paths (Path objects)
    """
    import earthaccess

    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Downloading %d granule(s) to %s …", len(granules), dest_dir)
    files = earthaccess.download(granules, str(dest_dir))
    paths = [Path(f) for f in files]
    logger.info("Downloaded: %s", [p.name for p in paths])
    return paths


def list_local_files(
    directory: Path | str,
    pattern: str = "*.hdf",
) -> list[Path]:
    """
    Return sorted list of HDF files already downloaded to directory.
    """
    directory = Path(directory)
    files = sorted(directory.glob(pattern))
    logger.info(
        "Found %d local file(s) matching '%s' in %s",
        len(files), pattern, directory,
    )
    return files


# ─────────────────────────────────────────────────────────
# HDF4 Readers — using rasterio/GDAL (no pyhdf required)
# ─────────────────────────────────────────────────────────

def list_hdf4_datasets(filepath: Path | str) -> list[str]:
    """
    List all subdataset names inside an HDF4 file using rasterio.

    Returns a list of short dataset names (e.g. 'LST_Day_1km').
    Full GDAL subdataset paths are also stored as .full_paths attribute
    on the returned list — use read_hdf4_dataset() which handles this
    transparently.
    """
    import rasterio

    filepath = str(filepath)
    short_names: list[str] = []
    full_paths: list[str] = []

    with rasterio.open(filepath) as ds:
        subdatasets = ds.subdatasets  # list of 'HDF4_EOS:...' strings

    for path in subdatasets:
        # Extract the trailing dataset name after the last ':'
        name = path.split(":")[-1]
        short_names.append(name)
        full_paths.append(path)

    result = short_names
    result.__class__ = type("DatasetList", (list,), {})  # type: ignore[assignment]
    result.full_paths = full_paths  # type: ignore[attr-defined]
    return result


def read_hdf4_dataset(
    filepath: Path | str,
    dataset_name: str,
) -> np.ndarray:
    """
    Read a single dataset from a MODIS HDF4 file using rasterio/GDAL.

    Parameters
    ----------
    filepath     : path to .hdf file
    dataset_name : short dataset name, e.g. 'LST_Day_1km'

    Returns
    -------
    numpy ndarray with raw data values (apply scale factor separately)
    """
    import rasterio

    filepath = str(filepath)

    # Get full GDAL subdataset path
    with rasterio.open(filepath) as ds:
        subdatasets = ds.subdatasets

    target_path = None
    for path in subdatasets:
        if path.split(":")[-1] == dataset_name:
            target_path = path
            break

    if target_path is None:
        available = [p.split(":")[-1] for p in subdatasets]
        raise KeyError(
            f"Dataset '{dataset_name}' not found in {filepath}.\n"
            f"Available: {available}"
        )

    with rasterio.open(target_path) as ds:
        data = ds.read()  # shape: (bands, rows, cols)

    # Squeeze single-band to 2-D
    if data.shape[0] == 1:
        data = data[0]

    return np.array(data)


def read_hdf4_dataset_metadata(
    filepath: Path | str,
    dataset_name: str,
) -> dict:
    """
    Read metadata (scale_factor, add_offset, fill_value) for a dataset.
    Useful for applying correct scaling without hard-coding constants.
    """
    import rasterio

    filepath = str(filepath)

    with rasterio.open(filepath) as ds:
        subdatasets = ds.subdatasets

    target_path = None
    for path in subdatasets:
        if path.split(":")[-1] == dataset_name:
            target_path = path
            break

    if target_path is None:
        return {}

    with rasterio.open(target_path) as ds:
        tags = ds.tags()
        profile = ds.profile
        nodata = ds.nodata

    meta = dict(tags)
    meta["nodata"] = nodata
    meta["dtype"]  = profile.get("dtype")
    return meta


# ─────────────────────────────────────────────────────────
# HDF5 Readers — using h5py
# ─────────────────────────────────────────────────────────

def read_hdf5_dataset(filepath: Path | str, dataset_path: str) -> np.ndarray:
    """
    Read a dataset from an HDF5 file (some MODIS products use HDF-EOS5).

    Parameters
    ----------
    filepath     : path to .h5 or .he5 file
    dataset_path : internal HDF5 path, e.g.
                   '/HDFEOS/GRIDS/MOD_Grid_LST/Data Fields/LST_Day_1km'
    """
    import h5py

    with h5py.File(str(filepath), "r") as f:
        data = f[dataset_path][()]

    return np.array(data)


def list_hdf5_datasets(filepath: Path | str) -> list[str]:
    """
    List all dataset paths inside an HDF5 file (recursive).
    """
    import h5py

    paths: list[str] = []

    def _visitor(name: str, obj: Any) -> None:
        if isinstance(obj, h5py.Dataset):
            paths.append(name)

    with h5py.File(str(filepath), "r") as f:
        f.visititems(_visitor)

    return paths


# ─────────────────────────────────────────────────────────
# Convenience: fetch one product for a date range
# ─────────────────────────────────────────────────────────

def fetch_product_date_range(
    short_name: str,
    version: str,
    start_date: str,
    end_date: str,
    bounding_box: tuple,
    dest_dir: Path,
    max_granules: int = 10,
) -> list[Path]:
    """
    One-stop function: search + download a MODIS product for a date range.
    """
    authenticate()
    granules = search_modis(
        short_name=short_name,
        version=version,
        start_date=start_date,
        end_date=end_date,
        bounding_box=bounding_box,
        max_results=max_granules,
    )
    if not granules:
        logger.warning(
            "No granules found for %s [%s → %s]",
            short_name, start_date, end_date,
        )
        return []

    return download_modis(granules, dest_dir)


def date_range(start: str, end: str) -> list[date]:
    """Generate a list of dates between start and end (inclusive)."""
    s = datetime.strptime(start, "%Y-%m-%d").date()
    e = datetime.strptime(end, "%Y-%m-%d").date()
    return [s + timedelta(days=i) for i in range((e - s).days + 1)]
