"""
AgriGuard AI — Fusion Model (Signature Contribution)
Joint CNN + weather embedding → composite risk score.
Combines image features, severity, weather, and soil into a unified risk embedding.
"""
import torch
import torch.nn as nn
import numpy as np
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

_fusion_model = None


class WeatherEmbedding(nn.Module):
    """Encodes weather + soil features into a dense vector."""

    def __init__(self, input_dim=10, embed_dim=32):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.LayerNorm(64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, embed_dim),
            nn.ReLU(),
        )

    def forward(self, x):
        return self.net(x)


class ImageFeatureExtractor(nn.Module):
    """Lightweight CNN encoder for image features."""

    def __init__(self, embed_dim=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(3, 32, 3, stride=2, padding=1), nn.ReLU(),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.ReLU(),
            nn.Conv2d(64, 128, 3, stride=2, padding=1), nn.ReLU(),
            nn.AdaptiveAvgPool2d((4, 4)),
        )
        self.fc = nn.Linear(128 * 4 * 4, embed_dim)

    def forward(self, x):
        features = self.net(x)
        features = features.view(features.size(0), -1)
        return self.fc(features)


class FusionModel(nn.Module):
    """
    Signature Contribution: Joint embedding of image + weather + severity.
    Outputs composite risk score (0-1) for spread + yield loss jointly.
    """

    def __init__(self):
        super().__init__()
        self.image_encoder = ImageFeatureExtractor(embed_dim=64)
        self.weather_encoder = WeatherEmbedding(input_dim=10, embed_dim=32)

        self.fusion_head = nn.Sequential(
            nn.Linear(64 + 32 + 3, 128),  # img + weather + [severity, confidence, uncertainty]
            nn.LayerNorm(128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 4),  # [composite_risk, spread_component, yield_component, confidence]
            nn.Sigmoid(),
        )

    def forward(self, image, weather_features, aux_features):
        img_emb = self.image_encoder(image)
        weather_emb = self.weather_encoder(weather_features)
        combined = torch.cat([img_emb, weather_emb, aux_features], dim=-1)
        return self.fusion_head(combined)


def _load_fusion():
    global _fusion_model
    if _fusion_model is None:
        _fusion_model = FusionModel()
        weights_path = f"{settings.MODEL_WEIGHTS_DIR}/{settings.FUSION_WEIGHTS}"
        try:
            _fusion_model.load_state_dict(torch.load(weights_path, map_location="cpu"))
            logger.info("Fusion model loaded")
        except FileNotFoundError:
            logger.warning(f"Fusion weights not found at {weights_path}.")
        _fusion_model.eval()
    return _fusion_model


def _build_weather_tensor(weather_data: dict) -> np.ndarray:
    daily = weather_data.get("daily", [{}])
    d = daily[0] if daily else {}
    soil = weather_data.get("soil", {})
    return np.array([
        float(d.get("temperature_max", 28)) / 50.0,
        float(d.get("temperature_min", 18)) / 50.0,
        float(d.get("relative_humidity", 65)) / 100.0,
        min(float(d.get("precipitation", 5)), 50.0) / 50.0,
        float(d.get("wind_speed", 15)) / 60.0,
        float(d.get("solar_irradiance", 200)) / 400.0,
        float(soil.get("ph", 6.5)) / 14.0,
        float(soil.get("moisture", 0.3)),
        float(soil.get("organic_carbon", 10)) / 50.0,
        float(soil.get("nitrogen", 0.1)) / 0.5,
    ], dtype=np.float32)


def _risk_label(score: float) -> str:
    if score < 0.25:
        return "low"
    elif score < 0.5:
        return "moderate"
    elif score < 0.75:
        return "high"
    else:
        return "critical"


def compute_fusion(
    image_bytes: bytes,
    weather_data: dict,
    severity_pct: float,
    classification_confidence: float,
    uncertainty: float,
) -> dict:
    """Compute fusion composite risk score."""
    if settings.MOCK_ML_PIPELINE:
        composite = round(0.234 * 1 + 0.46 * 0.5 + severity_pct / 200, 3)
        composite = min(composite, 0.99)
        return {
            "composite_risk": composite,
            "risk_label": _risk_label(composite),
            "factors": {
                "image_component": 0.38,
                "weather_component": 0.46,
                "severity_component": round(severity_pct / 100, 2),
            },
        }

    try:
        import torchvision.transforms as T
        from PIL import Image
        import io

        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        transform = T.Compose([T.Resize((128, 128)), T.ToTensor()])
        img_tensor = transform(image).unsqueeze(0)

        weather_np = _build_weather_tensor(weather_data)
        weather_tensor = torch.tensor(weather_np).unsqueeze(0)

        aux = torch.tensor([[severity_pct / 100.0, classification_confidence, uncertainty]])

        model = _load_fusion()
        with torch.no_grad():
            output = model(img_tensor, weather_tensor, aux)

        composite, spread_comp, yield_comp, conf = output[0].numpy()
        return {
            "composite_risk": round(float(composite), 4),
            "risk_label": _risk_label(float(composite)),
            "factors": {
                "image_component": round(float(spread_comp), 3),
                "weather_component": round(float(yield_comp), 3),
                "severity_component": round(severity_pct / 100, 3),
            },
        }

    except Exception as e:
        logger.error(f"Fusion model error: {e}")
        fallback = min((severity_pct / 100.0) * 0.6 + 0.2, 0.99)
        return {
            "composite_risk": round(fallback, 3),
            "risk_label": _risk_label(fallback),
            "factors": {"severity_component": round(severity_pct / 100, 2)},
        }
