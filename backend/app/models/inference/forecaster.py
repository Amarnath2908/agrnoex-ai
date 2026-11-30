"""
AgriGuard AI — LSTM Spread Forecaster
Predicts 14-day disease spread probability using weather + severity features.
Trained on physically-plausible synthetic dataset (humidity/rainfall-driven logistic growth).
"""
import torch
import torch.nn as nn
import numpy as np
import logging
from typing import List, Dict
from app.core.config import settings

logger = logging.getLogger(__name__)

_lstm_model = None


class SpreadLSTM(nn.Module):
    """
    LSTM forecaster for disease spread prediction.
    Input: (batch, seq_len=7, features=8)
      features: [temp, humidity, rainfall, wind_speed, severity_pct, soil_moisture, soil_ph, day_of_year_norm]
    Output: (batch, forecast_len=14) — daily spread probability
    """

    def __init__(self, input_size=8, hidden_size=64, num_layers=2, forecast_len=14, dropout=0.2):
        super().__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.forecast_len = forecast_len

        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Sequential(
            nn.Linear(hidden_size, 32),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(32, forecast_len),
            nn.Sigmoid(),
        )

    def forward(self, x):
        out, _ = self.lstm(x)
        out = self.dropout(out[:, -1, :])  # last timestep
        return self.fc(out)


def _load_lstm():
    global _lstm_model
    if _lstm_model is None:
        _lstm_model = SpreadLSTM()
        weights_path = f"{settings.MODEL_WEIGHTS_DIR}/{settings.LSTM_WEIGHTS}"
        try:
            _lstm_model.load_state_dict(torch.load(weights_path, map_location="cpu"))
            logger.info("LSTM forecaster loaded from weights")
        except FileNotFoundError:
            logger.warning(f"LSTM weights not found at {weights_path}. Using untrained model.")
        _lstm_model.eval()
    return _lstm_model


def _normalize_features(weather_data: dict, severity_pct: float) -> np.ndarray:
    """Build normalized 7-day x 8-feature input tensor from weather dict."""
    seq_len = 7
    features = []
    daily = weather_data.get("daily", [])

    for i in range(seq_len):
        day = daily[i] if i < len(daily) else (daily[-1] if daily else {})
        temp = (float(day.get("temperature_max", 28)) - 0) / 50.0
        humidity = float(day.get("relative_humidity", 65)) / 100.0
        rainfall = min(float(day.get("precipitation", 5)), 50.0) / 50.0
        wind = min(float(day.get("wind_speed", 15)), 60.0) / 60.0
        sev = severity_pct / 100.0
        soil_moist = float(weather_data.get("soil", {}).get("moisture", 0.3))
        soil_ph = (float(weather_data.get("soil", {}).get("ph", 6.5)) - 3.5) / 7.0
        doy = (i / 365.0)
        features.append([temp, humidity, rainfall, wind, sev, soil_moist, soil_ph, doy])

    return np.array(features, dtype=np.float32)  # (7, 8)


def _logistic_growth_fallback(severity_pct: float, humidity: float, days: int = 14) -> List[float]:
    """
    Physically-plausible synthetic spread model as fallback.
    Logistic growth: dS/dt = r * S * (1 - S/K)
    r driven by humidity + severity.
    """
    r = 0.03 + (humidity / 100.0) * 0.12
    K = 95.0
    S = severity_pct
    spread = []
    for d in range(days):
        S = S + r * S * (1 - S / K)
        S = min(S, K)
        prob = min(S / 100.0, 0.99)
        spread.append(round(prob, 4))
    return spread


def forecast_spread(weather_data: dict, severity_pct: float) -> dict:
    """Forecast 14-day spread probabilities with uncertainty bands."""
    if settings.MOCK_ML_PIPELINE:
        base = [0.23, 0.27, 0.31, 0.36, 0.41, 0.46, 0.50, 0.54, 0.57, 0.60, 0.63, 0.65, 0.67, 0.69]
        daily_forecast = [
            {
                "day": i + 1,
                "spread_probability": v,
                "lower_ci": round(max(0, v - 0.08), 3),
                "upper_ci": round(min(1, v + 0.08), 3),
            }
            for i, v in enumerate(base)
        ]
        return {
            "spread_7d": base[6],
            "spread_14d": base[13],
            "daily_forecast": daily_forecast,
            "model": "mock",
        }

    try:
        features = _normalize_features(weather_data, severity_pct)
        input_tensor = torch.tensor(features).unsqueeze(0)  # (1, 7, 8)
        model = _load_lstm()

        # Monte Carlo passes for uncertainty
        n_passes = 20
        all_preds = []
        model.train()  # enable dropout
        for _ in range(n_passes):
            with torch.no_grad():
                pred = model(input_tensor).numpy()[0]
            all_preds.append(pred)
        model.eval()

        preds = np.array(all_preds)  # (n_passes, 14)
        mean_pred = preds.mean(axis=0)
        std_pred = preds.std(axis=0)

        daily_forecast = [
            {
                "day": i + 1,
                "spread_probability": round(float(mean_pred[i]), 4),
                "lower_ci": round(float(max(0, mean_pred[i] - 1.96 * std_pred[i])), 4),
                "upper_ci": round(float(min(1, mean_pred[i] + 1.96 * std_pred[i])), 4),
            }
            for i in range(14)
        ]

        return {
            "spread_7d": round(float(mean_pred[6]), 4),
            "spread_14d": round(float(mean_pred[13]), 4),
            "daily_forecast": daily_forecast,
            "model": "lstm",
        }

    except Exception as e:
        logger.error(f"LSTM forecaster error: {e}")
        humidity = weather_data.get("avg_humidity", 65.0)
        fallback = _logistic_growth_fallback(severity_pct, humidity)
        daily_forecast = [
            {
                "day": i + 1,
                "spread_probability": fallback[i],
                "lower_ci": round(max(0, fallback[i] - 0.10), 3),
                "upper_ci": round(min(1, fallback[i] + 0.10), 3),
            }
            for i in range(14)
        ]
        return {
            "spread_7d": fallback[6],
            "spread_14d": fallback[13],
            "daily_forecast": daily_forecast,
            "model": "logistic_fallback",
        }
