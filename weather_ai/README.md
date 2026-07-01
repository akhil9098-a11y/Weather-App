# 🌍 Satellite Weather Prediction AI

A complete machine-learning pipeline for **7-day weather forecasting** using **NASA MODIS/Aqua-Terra satellite data**. Built with an ensemble of **XGBoost** (fast, interpretable) and **CNN-LSTM** (deep spatiotemporal learning), entirely runnable on CPU.

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.10+
- A free [NASA Earthdata account](https://urs.earthdata.nasa.gov/users/new) *(required for data download)*

### 2. Install Dependencies

```bash
cd weather_ai
pip install -r requirements.txt
```

### 3. Configure Credentials

Create a `.env` file in the `weather_ai/` directory:

```
NASA_EARTHDATA_USERNAME=your_username
NASA_EARTHDATA_PASSWORD=your_password
```

### 4. Run the Notebooks in Order

```
notebooks/
├── 01_data_ingestion.ipynb        ← Download MODIS satellite tiles
├── 02_feature_engineering.ipynb   ← Extract weather features
├── 03_model_training.ipynb        ← Train XGBoost + CNN-LSTM ensemble
├── 04_evaluation.ipynb            ← Evaluate forecast accuracy
└── 05_inference.ipynb             ← Predict weather for any location + date
```

Launch Jupyter:
```bash
jupyter notebook notebooks/
```

---

## 📡 Data Sources

| MODIS Product | Description | Resolution |
|---|---|---|
| `MOD11A1` | Land Surface Temperature (day/night) | 1 km daily |
| `MYD11A1` | Aqua LST (complementary) | 1 km daily |
| `MOD07_L2` | Atmospheric Profile (humidity, air temp) | 5 km |
| `MOD06_L2` | Cloud Properties (fraction, optical depth) | 1–5 km |
| `MOD04_L2` | Aerosol Optical Depth | 10 km |

---

## 🧠 Model Architecture

```
MODIS Satellite Features (30-day lookback)
         │
         ├──► XGBoost (MultiOutputRegressor)  ──────────┐
         │                                               │
         └──► Conv1D → MaxPool → LSTM → Dense ──────────┤
                                                         │
                                              Ensemble (weighted avg)
                                                         │
                                              7-Day Forecast
                                    (Temp, Humidity, Precipitation,
                                     Cloud Cover, Storm Risk)
```

---

## 📂 Project Structure

```
weather_ai/
├── data/
│   ├── raw/           ← Downloaded MODIS HDF files
│   ├── processed/     ← Extracted feature time series (Parquet)
│   └── cache/         ← Intermediate numpy arrays
├── models/
│   ├── cnn_lstm/      ← Saved Keras model weights
│   └── xgboost/       ← Saved XGBoost models (joblib)
├── notebooks/         ← Jupyter notebooks (run in order)
├── src/               ← Reusable Python modules
├── requirements.txt
└── README.md
```

---

## 📊 Predicted Variables

| Variable | Unit | Source Product |
|---|---|---|
| Land Surface Temperature | °C | MOD11A1 |
| Air Temperature (850 hPa) | °C | MOD07_L2 |
| Relative Humidity | % | MOD07_L2 |
| Cloud Cover Fraction | 0–1 | MOD06_L2 |
| Cloud Optical Thickness | — | MOD06_L2 |
| Precipitation Proxy (AOD) | — | MOD04_L2 |
| Storm Risk Index | 0–1 (derived) | Combined |

---

## ⚙️ Configuration

Edit `src/config.py` to change:
- **Bounding box** (lat/lon region of interest)
- **Date range** for training data
- **Lookback window** (default: 30 days)
- **Forecast horizon** (default: 7 days)
- **Model hyperparameters**

---

## 📈 Expected Performance (Baseline)

| Metric | Day 1 | Day 3 | Day 7 |
|---|---|---|---|
| Temp RMSE | ~1.5°C | ~2.8°C | ~4.5°C |
| Humidity MAE | ~5% | ~9% | ~14% |
| Cloud Cover R² | ~0.82 | ~0.68 | ~0.51 |

*Performance varies by region and season.*

---

## 🔧 Troubleshooting

**`earthaccess` login fails** → Check your `.env` credentials and ensure your Earthdata account is verified.

**HDF4 read errors** → Install `pyhdf` from conda-forge: `conda install -c conda-forge pyhdf`

**Memory issues** → Reduce `CHUNK_SIZE` in `src/config.py` or use a smaller bounding box.

---

## 📚 References

- [NASA MODIS Product Description](https://modis.gsfc.nasa.gov/data/dataprod/)
- [earthaccess Documentation](https://earthaccess.readthedocs.io/)
- [MetPy — Meteorological Python](https://unidata.github.io/MetPy/)
- [ECMWF ML for Weather](https://www.ecmwf.int/en/learning/training/machine-learning-earth-systems-modelling)
