"""
Agronex AI — Urgency Scoring Model Inference
Loads urgency_model.pkl (XGBoost Regressor) to synthesize 8 pipeline features into a single 0-100 score + action label.
"""

import os
import pickle
import numpy as np
import pandas as pd
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

_urgency_model = None
MODEL_PATH = f"{settings.MODEL_WEIGHTS_DIR}/urgency_model.pkl"

# Mapping PlantVillage class names to integers 0-37
DISEASE_CLASSES_MAP = {
    "Apple___Apple_scab": 0, "Apple___Black_rot": 1, "Apple___Cedar_apple_rust": 2, "Apple___healthy": 3,
    "Blueberry___healthy": 4, "Cherry_(including_sour)___Powdery_mildew": 5, "Cherry_(including_sour)___healthy": 6,
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": 7, "Corn_(maize)___Common_rust_": 8,
    "Corn_(maize)___Northern_Leaf_Blight": 9, "Corn_(maize)___healthy": 10, "Grape___Black_rot": 11,
    "Grape___Esca_(Black_Measles)": 12, "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": 13, "Grape___healthy": 14,
    "Orange___Haunglongbing_(Citrus_greening)": 15, "Peach___Bacterial_spot": 16, "Peach___healthy": 17,
    "Pepper,_bell___Bacterial_spot": 18, "Pepper,_bell___healthy": 19, "Potato___Early_blight": 20,
    "Potato___Late_blight": 21, "Potato___healthy": 22, "Raspberry___healthy": 23, "Soybean___healthy": 24,
    "Squash___Powdery_mildew": 25, "Strawberry___Leaf_scorch": 26, "Strawberry___healthy": 27,
    "Tomato___Bacterial_spot": 28, "Tomato___Early_blight": 29, "Tomato___Late_blight": 30,
    "Tomato___Leaf_Mold": 31, "Tomato___Septoria_leaf_spot": 32, "Tomato___Spider_mites Two-spotted_spider_mite": 33,
    "Tomato___Target_Spot": 34, "Tomato___Tomato_Yellow_Leaf_Curl_Virus": 35, "Tomato___Tomato_mosaic_virus": 36,
    "Tomato___healthy": 37
}

def _load_urgency_model():
    global _urgency_model
    if _urgency_model is None:
        if os.path.exists(MODEL_PATH):
            try:
                with open(MODEL_PATH, "rb") as f:
                    _urgency_model = pickle.load(f)
                logger.info("XGBoost urgency model loaded successfully")
            except Exception as e:
                logger.warning(f"Could not load urgency model: {e}")
        else:
            logger.warning(f"Urgency model file not found at {MODEL_PATH}")
    return _urgency_model

def calculate_urgency_score(
    disease_class: str,
    severity_pct: float,
    spread_7d: float,
    spread_14d: float,
    humidity: float,
    rainfall_7d: float,
    soil_ph: float,
    co_infection_flag: bool = False
) -> dict:
    """
    Synthesizes 8 pipeline features into a single calibrated Urgency Score (0-100) + action label.
    """
    if "healthy" in disease_class.lower() or float(severity_pct) == 0.0:
        return {
            "score": 0.0,
            "level": "ROUTINE",
            "color": "#4ade80",
            "badge": "🟢",
            "action_text": "Monitor normally",
            "banner_text": "🟢 ROUTINE — Continue normal monitoring"
        }

    model = _load_urgency_model()

    disease_idx = DISEASE_CLASSES_MAP.get(disease_class, 20) # Default to 20 if unknown
    co_inf = 1 if co_infection_flag else 0

    if model is not None:
        X = pd.DataFrame([{
            'disease_class_encoded': disease_idx,
            'severity_percent': float(severity_pct),
            'spread_probability_7day': float(spread_7d),
            'spread_probability_14day': float(spread_14d),
            'current_humidity': float(humidity),
            'rainfall_forecast_7day': float(rainfall_7d),
            'soil_ph': float(soil_ph),
            'co_infection_flag': co_inf,
        }])
        raw_score = float(model.predict(X)[0])
    else:
        # Heuristic fallback if model failed to load
        raw_score = (severity_pct * 0.35) + (spread_7d * 35.0) + ((humidity / 100.0) * 15.0) + (co_inf * 15.0)

    score = round(max(0.0, min(100.0, raw_score)), 1)

    if score >= 76.0:
        level = "CRITICAL"
        color = "#ef4444"
        badge = "🔴"
        action_text = "Immediate action required"
        banner_text = "🔴 CRITICAL — Immediate action required"
    elif score >= 51.0:
        level = "ACT TODAY"
        color = "#fb923c"
        badge = "🟠"
        action_text = "Treat within 48 hours"
        banner_text = "🟠 ACT TODAY — Treat within 48 hours"
    elif score >= 26.0:
        level = "WATCH"
        color = "#fbbf24"
        badge = "🟡"
        action_text = "Increased attention needed"
        banner_text = "🟡 WATCH — Monitor closely"
    else:
        level = "ROUTINE"
        color = "#4ade80"
        badge = "🟢"
        action_text = "Monitor normally"
        banner_text = "🟢 ROUTINE — Continue normal monitoring"

    return {
        "score": score,
        "level": level,
        "color": color,
        "badge": badge,
        "action_text": action_text,
        "banner_text": banner_text
    }
