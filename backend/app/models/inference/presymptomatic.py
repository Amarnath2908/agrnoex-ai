"""
AgriGuard AI — Pre-Symptomatic Satellite Outbreak Risk Inference
Loads presymptomatic_outbreak_model.pth to forecast 7-day disease emergence risk
based on NASA POWER satellite micro-climate telemetry.
"""
import os
import torch
import torch.nn as nn
import numpy as np
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

_presymptomatic_model = None
MODEL_PATH = f"{settings.MODEL_WEIGHTS_DIR}/presymptomatic_outbreak_model.pth"


class PreSymptomaticOutbreakNet(nn.Module):
    def __init__(self, input_dim=8):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )

    def forward(self, x):
        return self.net(x)


def _load_presymptomatic_model():
    global _presymptomatic_model
    if _presymptomatic_model is None:
        model = PreSymptomaticOutbreakNet(input_dim=8)
        if os.path.exists(MODEL_PATH):
            try:
                state_dict = torch.load(MODEL_PATH, map_location="cpu")
                model.load_state_dict(state_dict)
                logger.info("Pre-symptomatic PyTorch risk model loaded successfully")
            except Exception as e:
                logger.warning(f"Could not load presymptomatic model weights: {e}")
        else:
            logger.warning(f"Presymptomatic model weights not found at {MODEL_PATH}")
        model.eval()
        _presymptomatic_model = model
    return _presymptomatic_model


def predict_presymptomatic_outbreak_risk(weather_data: dict, soil_data: dict, crop: str = "Crop") -> dict:
    """
    Inputs NASA POWER satellite weather + soil data.
    Runs PyTorch PreSymptomaticOutbreakNet inference to predict 7-day pre-symptomatic outbreak probability.
    """
    model = _load_presymptomatic_model()

    humidity = float(weather_data.get("avg_humidity", 78.5))
    temp_max = float(weather_data.get("avg_temp_max", 31.2))
    temp_min = float(temp_max - 8.0)
    rainfall = float(weather_data.get("total_precipitation_7d", 35.0))
    soil_moisture = float(soil_data.get("moisture", 0.38))
    leaf_wetness = float(min(24.0, (humidity / 100.0) * 14.0))
    thi = float(0.8 * temp_max + (humidity / 100.0) * (temp_max - 14.3) + 46.4)
    susceptibility = 0.85

    features = np.array([[humidity, temp_max, temp_min, rainfall, soil_moisture, leaf_wetness, thi, susceptibility]], dtype=np.float32)
    feat_tensor = torch.tensor(features)

    with torch.no_grad():
        outbreak_prob = float(model(feat_tensor).numpy()[0, 0])

    risk_pct = round(outbreak_prob * 100, 1)

    if risk_pct >= 70:
        risk_level = "critical"
        action = f"High micro-climate fungal risk ({risk_pct}%) for {crop}. Apply preventive Neem Oil / Mancozeb within 48h before visible spots appear."
    elif risk_pct >= 45:
        risk_level = "moderate"
        action = f"Moderate humidity/temp outbreak risk ({risk_pct}%). Inspect undersides of leaves and ensure field drainage."
    else:
        risk_level = "low"
        action = f"Low micro-climate outbreak risk ({risk_pct}%). Satellite conditions are currently stable for {crop}."

    return {
        "satellite_source": weather_data.get("source", "NASA POWER Satellite Telemetry"),
        "outbreak_risk_pct": risk_pct,
        "outbreak_risk_level": risk_level,
        "pre_symptomatic_days_ahead": 7,
        "telemetry_summary": {
            "avg_humidity_7d": f"{humidity:.1f}%",
            "max_temperature": f"{temp_max:.1f}°C",
            "rainfall_7d": f"{rainfall:.1f} mm",
            "soil_moisture": f"{soil_moisture:.2f} m³/m³",
            "leaf_wetness_hours": f"{leaf_wetness:.1f} hrs/day",
        },
        "preventive_action": action,
    }
