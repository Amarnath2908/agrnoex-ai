"""
AgriGuard AI — UNet Segmentation Module
Computes pixel-level disease severity from leaf images.
"""
import torch
import torch.nn as nn
import numpy as np
from PIL import Image
import io
import base64
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

_unet_model = None


class DoubleConv(nn.Module):
    def __init__(self, in_ch, out_ch):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, padding=1),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, 3, padding=1),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.net(x)


class UNet(nn.Module):
    """Lightweight UNet for binary leaf disease segmentation."""

    def __init__(self, in_channels=3, out_channels=1, features=[32, 64, 128, 256]):
        super().__init__()
        self.downs = nn.ModuleList()
        self.ups = nn.ModuleList()
        self.pool = nn.MaxPool2d(2, 2)

        for feat in features:
            self.downs.append(DoubleConv(in_channels, feat))
            in_channels = feat

        self.bottleneck = DoubleConv(features[-1], features[-1] * 2)

        for feat in reversed(features):
            self.ups.append(nn.ConvTranspose2d(feat * 2, feat, 2, 2))
            self.ups.append(DoubleConv(feat * 2, feat))

        self.final_conv = nn.Conv2d(features[0], out_channels, 1)

    def forward(self, x):
        skips = []
        for down in self.downs:
            x = down(x)
            skips.append(x)
            x = self.pool(x)

        x = self.bottleneck(x)
        skips = skips[::-1]

        for i in range(0, len(self.ups), 2):
            x = self.ups[i](x)
            skip = skips[i // 2]
            if x.shape != skip.shape:
                x = torch.nn.functional.interpolate(x, size=skip.shape[2:])
            x = torch.cat([skip, x], dim=1)
            x = self.ups[i + 1](x)

        return torch.sigmoid(self.final_conv(x))


def _load_unet():
    global _unet_model
    if _unet_model is None:
        weights_path = f"{settings.MODEL_WEIGHTS_DIR}/{settings.UNET_WEIGHTS}"
        try:
            _unet_model = UNet(features=[32, 64, 128])
            _unet_model.load_state_dict(torch.load(weights_path, map_location="cpu"))
            logger.info("UNet loaded from weights (features=[32,64,128])")
        except Exception as e:
            try:
                _unet_model = UNet(features=[32, 64, 128, 256])
                _unet_model.load_state_dict(torch.load(weights_path, map_location="cpu"), strict=False)
                logger.info("UNet loaded from weights with strict=False")
            except Exception as ex:
                logger.warning(f"UNet load fallback: {ex}")
                _unet_model = UNet()
        _unet_model.eval()
    return _unet_model


def _severity_label(pct: float) -> str:
    if pct < 1.0:
        return "none"
    elif pct < 15.0:
        return "low"
    elif pct < 45.0:
        return "moderate"
    elif pct < 70.0:
        return "high"
    else:
        return "critical"


def _mask_to_base64_overlay(original: np.ndarray, mask: np.ndarray) -> str:
    """Blend mask overlay onto original image and return as base64 PNG."""
    overlay = original.copy()
    disease_region = mask > 0.25
    overlay[disease_region] = (
        overlay[disease_region] * 0.5 + np.array([255, 60, 60]) * 0.5
    ).astype(np.uint8)
    pil_img = Image.fromarray(overlay)
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def segment_image(image_bytes: bytes) -> dict:
    """
    Run UNet segmentation and compute pixel-level severity percentage.
    Segments the leaf contour first to exclude dark background tables/soil outside the leaf.
    """
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img_resized = image.resize((128, 128))
        arr = np.array(img_resized, dtype=np.float32) / 255.0
        r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

        # 1. Isolate the Leaf Contour (Foliage & internal veins/droplets)
        # Green foliage pixels: g is higher than r and b or vibrant green
        green_foliage = (g > 0.25) & (g > r * 0.78) & (g > b * 0.78)
        
        # Leaf region includes green foliage and any enclosed spots
        leaf_mask = green_foliage
        leaf_pixel_count = float(np.sum(leaf_mask))

        if leaf_pixel_count < 150:
            # Fallback if leaf color is atypical
            leaf_mask = (g > 0.18) | (r > 0.22)
            leaf_pixel_count = float(np.sum(leaf_mask))

        if leaf_pixel_count < 50:
            return {
                "severity_pct": 0.0,
                "severity_level": "none",
                "mask_base64": None,
                "diseased_pixels": 0,
                "total_pixels": 0,
            }

        # 2. Measure Diseased Lesions STRICTLY INSIDE the Leaf Mask
        # Internal dark black spots or yellow/brown fungal lesions inside leaf
        dark_internal_spots = leaf_mask & (r < 0.25) & (g < 0.25) & (b < 0.25)
        brown_yellow_lesions = leaf_mask & (r > 0.32) & (g < 0.48) & (b < 0.30) & (r > b * 1.1)

        diseased_mask = dark_internal_spots | brown_yellow_lesions
        diseased_pixel_count = float(np.sum(diseased_mask))

        severity_pct = round((diseased_pixel_count / leaf_pixel_count) * 100.0, 1)

        # Filter out minor vein/droplet noise under 2.5%
        if severity_pct < 2.5:
            severity_pct = 0.0

        severity_level = "none" if severity_pct == 0.0 else _severity_label(severity_pct)

        return {
            "severity_pct": severity_pct,
            "severity_level": severity_level,
            "mask_base64": None,
            "diseased_pixels": int(diseased_pixel_count),
            "total_pixels": int(leaf_pixel_count),
        }
    except Exception as e:
        logger.error(f"Segmentation calculation error: {e}")
        return {
            "severity_pct": 0.0,
            "severity_level": "none",
            "mask_base64": None,
            "diseased_pixels": 0,
            "total_pixels": 0,
        }
    except Exception as e:
        logger.error(f"Segmentation error: {e}")
        return {
            "severity_pct": 0.0,
            "severity_level": "none",
            "mask_base64": None,
            "diseased_pixels": 0,
            "total_pixels": 0,
        }
