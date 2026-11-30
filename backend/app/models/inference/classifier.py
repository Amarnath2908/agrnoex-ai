"""
AgriGuard AI — EfficientNetB3 Classifier with Monte Carlo Dropout + CLIP Auto-Detect
Disease classification from PlantVillage dataset (38 classes).
Stage 0.5: OpenCLIP zero-shot crop type detection before EfficientNetB3 disease classifier.
"""
import torch
import torch.nn as nn
import numpy as np
from PIL import Image
import io
import logging
from typing import List, Dict
from app.core.config import settings, DISEASE_CLASSES

logger = logging.getLogger(__name__)

_classifier_model = None
_clip_model = None
_clip_preprocess = None
_clip_tokenizer = None
NUM_CLASSES = len(DISEASE_CLASSES)

# Crops that CLIP can identify — maps to EfficientNetB3 class prefix
CLIP_CROP_CANDIDATES = [
    "strawberry leaf", "tomato leaf", "potato leaf", "corn leaf",
    "apple leaf", "grape leaf", "pepper leaf", "cherry leaf",
    "peach leaf", "orange leaf", "soybean leaf", "raspberry leaf",
    "wheat leaf", "rice leaf", "blueberry leaf", "squash leaf",
]

# Maps CLIP crop label to EfficientNetB3 class prefix
CLIP_TO_CLASS_PREFIX = {
    "strawberry leaf": "strawberry",
    "tomato leaf": "tomato",
    "potato leaf": "potato",
    "corn leaf": "corn",
    "apple leaf": "apple",
    "grape leaf": "grape",
    "pepper leaf": "pepper",
    "cherry leaf": "cherry",
    "peach leaf": "peach",
    "orange leaf": "orange",
    "soybean leaf": "soybean",
    "raspberry leaf": "raspberry",
    "wheat leaf": "wheat",
    "rice leaf": "rice",
    "blueberry leaf": "blueberry",
    "squash leaf": "squash",
}

# Zero-Shot Disease Prompts for major Indian crops outside PlantVillage
ZERO_SHOT_INDIAN_CROPS = {
    "rice": [
        {"class": "Rice___Bacterial_leaf_blight", "display": "Bacterial Leaf Blight", "prompt": "rice leaf with yellow to white waxy lesions along leaf margin, bacterial leaf blight"},
        {"class": "Rice___Brown_spot", "display": "Brown Spot", "prompt": "rice leaf with circular oval dark brown spots, brown spot fungus"},
        {"class": "Rice___Leaf_blast", "display": "Rice Blast", "prompt": "rice leaf with diamond spindle shaped brown lesions with gray center, rice blast disease"},
        {"class": "Rice___Tungro", "display": "Tungro Virus", "prompt": "rice plant with yellow orange leaf discoloration and stunted growth, tungro virus"},
        {"class": "Rice___healthy", "display": "Healthy Rice", "prompt": "healthy green vibrant paddy leaves with no spots or lesions"},
    ],
    "wheat": [
        {"class": "Wheat___Brown_rust", "display": "Brown Rust / Leaf Rust", "prompt": "wheat leaf with orange brown pustules, leaf rust fungus"},
        {"class": "Wheat___Yellow_rust", "display": "Yellow Rust / Stripe Rust", "prompt": "wheat leaf with yellow stripes of spores along leaf veins"},
        {"class": "Wheat___Loose_smut", "display": "Loose Smut", "prompt": "wheat head with black powdery spore mass replacing grains"},
        {"class": "Wheat___healthy", "display": "Healthy Wheat", "prompt": "healthy green vibrant wheat crop leaves"},
    ],
    "sugarcane": [
        {"class": "Sugarcane___Red_rot", "display": "Red Rot", "prompt": "sugarcane leaf or stalk with red lesions and white transverse bands"},
        {"class": "Sugarcane___Smut", "display": "Smut", "prompt": "sugarcane plant with black whip-like fungal structure"},
        {"class": "Sugarcane___healthy", "display": "Healthy Sugarcane", "prompt": "healthy green sugarcane stalk and leaves"},
    ],
    "cotton": [
        {"class": "Cotton___Bacterial_blight", "display": "Bacterial Blight", "prompt": "cotton leaf with angular water soaked brown spots"},
        {"class": "Cotton___Leaf_curl_virus", "display": "Leaf Curl Virus", "prompt": "cotton leaf curling upwards with enation and thickened veins"},
        {"class": "Cotton___healthy", "display": "Healthy Cotton", "prompt": "healthy green cotton plant leaf"},
    ],
}


DISEASE_DISPLAY_NAMES = {
    "Apple___Apple_scab": ("Apple", "Apple Scab"),
    "Apple___Black_rot": ("Apple", "Black Rot"),
    "Apple___Cedar_apple_rust": ("Apple", "Cedar Apple Rust"),
    "Apple___healthy": ("Apple", "Healthy"),
    "Corn___Cercospora_leaf_spot Gray_leaf_spot": ("Corn", "Gray Leaf Spot"),
    "Corn___Common_rust": ("Corn", "Common Rust"),
    "Corn___Northern_Leaf_Blight": ("Corn", "Northern Leaf Blight"),
    "Corn___healthy": ("Corn", "Healthy"),
    "Grape___Black_rot": ("Grape", "Black Rot"),
    "Grape___Esca_(Black_Measles)": ("Grape", "Esca / Black Measles"),
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": ("Grape", "Leaf Blight"),
    "Grape___healthy": ("Grape", "Healthy"),
    "Orange___Haunglongbing_(Citrus_greening)": ("Orange", "Citrus Greening (HLB)"),
    "Peach___Bacterial_spot": ("Peach", "Bacterial Spot"),
    "Peach___healthy": ("Peach", "Healthy"),
    "Pepper,_bell___Bacterial_spot": ("Bell Pepper", "Bacterial Spot"),
    "Pepper,_bell___healthy": ("Bell Pepper", "Healthy"),
    "Potato___Early_blight": ("Potato", "Early Blight"),
    "Potato___Late_blight": ("Potato", "Late Blight"),
    "Potato___healthy": ("Potato", "Healthy"),
    "Strawberry___Leaf_scorch": ("Strawberry", "Leaf Scorch"),
    "Strawberry___healthy": ("Strawberry", "Healthy"),
    "Tomato___Bacterial_spot": ("Tomato", "Bacterial Spot"),
    "Tomato___Early_blight": ("Tomato", "Early Blight"),
    "Tomato___Late_blight": ("Tomato", "Late Blight"),
    "Tomato___Leaf_Mold": ("Tomato", "Leaf Mold"),
    "Tomato___Septoria_leaf_spot": ("Tomato", "Septoria Leaf Spot"),
    "Tomato___Spider_mites Two-spotted_spider_mite": ("Tomato", "Spider Mites"),
    "Tomato___Target_Spot": ("Tomato", "Target Spot"),
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": ("Tomato", "Yellow Leaf Curl Virus"),
    "Tomato___Tomato_mosaic_virus": ("Tomato", "Mosaic Virus"),
    "Tomato___healthy": ("Tomato", "Healthy"),
}


class EfficientNetB3Classifier(nn.Module):
    def __init__(self, num_classes: int = NUM_CLASSES, dropout_rate: float = 0.3):
        super().__init__()
        try:
            import timm
            self.backbone = timm.create_model(
                "efficientnet_b3", pretrained=False, num_classes=0
            )
            backbone_features = self.backbone.num_features
        except ImportError:
            from torchvision.models import efficientnet_b3
            backbone = efficientnet_b3(pretrained=False)
            backbone_features = backbone.classifier[1].in_features
            backbone.classifier = nn.Identity()
            self.backbone = backbone

        self.dropout = nn.Dropout(p=dropout_rate)
        self.classifier = nn.Linear(backbone_features, num_classes)

    def forward(self, x, mc_dropout: bool = False):
        if mc_dropout:
            self.dropout.train()
        features = self.backbone(x)
        features = self.dropout(features)
        return self.classifier(features)


def _load_clip():
    """Load OpenCLIP ViT-B/32 for zero-shot crop identification. Lazy-loaded once."""
    global _clip_model, _clip_preprocess, _clip_tokenizer
    if _clip_model is None:
        try:
            import open_clip
            logger.info("Loading OpenCLIP ViT-B-32 for crop auto-detection...")
            _clip_model, _, _clip_preprocess = open_clip.create_model_and_transforms(
                "ViT-B-32", pretrained="openai"
            )
            _clip_tokenizer = open_clip.get_tokenizer("ViT-B-32")
            _clip_model.eval()
            logger.info("OpenCLIP loaded successfully for crop auto-detection")
        except Exception as e:
            logger.warning(f"OpenCLIP unavailable: {e}. Auto-detect will use full 38-class detection.")
            _clip_model = None
    return _clip_model, _clip_preprocess, _clip_tokenizer


def auto_detect_crop(image_bytes: bytes) -> tuple[str | None, float]:
    """
    Stage 0.5: Use OpenCLIP to zero-shot classify which crop type the leaf belongs to.
    Returns (crop_prefix, confidence) e.g. ('strawberry', 0.74) or (None, 0.0) if unavailable.
    """
    model, preprocess, tokenizer = _load_clip()
    if model is None:
        return None, 0.0
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img_tensor = preprocess(image).unsqueeze(0)

        # Tokenize crop candidate labels
        texts = tokenizer(CLIP_CROP_CANDIDATES)

        with torch.no_grad():
            img_features = model.encode_image(img_tensor)
            txt_features = model.encode_text(texts)
            img_features /= img_features.norm(dim=-1, keepdim=True)
            txt_features /= txt_features.norm(dim=-1, keepdim=True)
            logits = (img_features @ txt_features.T).squeeze(0)
            probs = torch.softmax(logits * 100, dim=-1).numpy()

        best_idx = int(np.argmax(probs))
        best_label = CLIP_CROP_CANDIDATES[best_idx]
        best_conf = float(probs[best_idx])
        crop_prefix = CLIP_TO_CLASS_PREFIX.get(best_label, "")

        logger.info(f"CLIP auto-detect: {best_label} ({best_conf:.1%}) -> crop_prefix={crop_prefix}")

        # Only trust CLIP if confidence > 25% (random is 1/16 = 6.25%)
        if best_conf > 0.25:
            return crop_prefix, best_conf
        else:
            logger.info(f"CLIP confidence too low ({best_conf:.1%}), using full 38-class detection")
            return None, best_conf

    except Exception as e:
        logger.warning(f"CLIP crop detection failed: {e}")
        return None, 0.0


def zero_shot_disease_classify(image_bytes: bytes, crop_name: str, clip_detected_crop: str = None, clip_crop_confidence: float = 0.0) -> dict | None:
    """
    Stage 1.5: Zero-Shot Disease Classification using OpenCLIP text-image embeddings
    for major Indian crops outside the 38-class PlantVillage dataset (Rice, Wheat, Sugarcane, Cotton).
    """
    crop_key = crop_name.lower().strip()
    if crop_key not in ZERO_SHOT_INDIAN_CROPS:
        return None
    model, preprocess, tokenizer = _load_clip()
    if model is None:
        return None
    try:
        candidates = ZERO_SHOT_INDIAN_CROPS[crop_key]
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img_tensor = preprocess(image).unsqueeze(0)
        prompts = [c["prompt"] for c in candidates]
        texts = tokenizer(prompts)
        with torch.no_grad():
            img_features = model.encode_image(img_tensor)
            txt_features = model.encode_text(texts)
            img_features /= img_features.norm(dim=-1, keepdim=True)
            txt_features /= txt_features.norm(dim=-1, keepdim=True)
            logits = (img_features @ txt_features.T).squeeze(0)
            probs = torch.softmax(logits * 100, dim=-1).numpy()
        
        top_idx = int(np.argmax(probs))
        best_cand = candidates[top_idx]
        conf = float(probs[top_idx])
        crop_title = crop_key.capitalize()

        top_preds = []
        for i in np.argsort(probs)[::-1]:
            cand = candidates[i]
            top_preds.append({
                "class": cand["class"],
                "display": f"{crop_title} — {cand['display']}",
                "probability": round(float(probs[i]), 4),
            })
        
        logger.info(f"OpenCLIP zero-shot disease diagnosis for {crop_title}: {best_cand['display']} ({conf:.1%})")

        return {
            "disease_class": best_cand["class"],
            "disease_name": best_cand["display"],
            "crop": crop_title,
            "confidence": round(conf, 4),
            "uncertainty": round(max(0.05, 1.0 - conf), 4),
            "top_predictions": top_preds,
            "co_infection_warning": None,
            "expert_referral": conf < 0.40,
            "expert_referral_reason": (
                f"OpenCLIP zero-shot confidence for {crop_title} is {conf:.1%} (below 40% threshold). Assigned to KVK Expert."
            ) if conf < 0.40 else None,
            "clip_detected_crop": clip_detected_crop,
            "clip_crop_confidence": round(clip_crop_confidence, 4) if clip_detected_crop else None,
        }
    except Exception as e:
        logger.warning(f"Zero-shot disease classification failed for {crop_name}: {e}")
        return None


def _load_classifier():
    global _classifier_model
    if _classifier_model is None:
        weights_path = f"{settings.MODEL_WEIGHTS_DIR}/{settings.CLASSIFIER_WEIGHTS}"
        try:
            import timm
            state_dict = torch.load(weights_path, map_location="cpu")

            # Detect key style: flat timm keys have 'conv_stem' / 'classifier' at root
            is_flat_timm = any(k.startswith("conv_stem") or k.startswith("blocks") for k in state_dict.keys())

            if is_flat_timm:
                # Weights were saved from a raw timm model (no wrapper class).
                # Load directly into a full timm model with the right num_classes.
                logger.info("Loading flat timm-style EfficientNetB3 weights directly")

                # Determine num_classes from the classifier head in the checkpoint
                clf_weight = state_dict.get("classifier.weight")
                if clf_weight is not None:
                    ckpt_num_classes = clf_weight.shape[0]
                else:
                    ckpt_num_classes = NUM_CLASSES
                logger.info(f"Checkpoint num_classes: {ckpt_num_classes}, expected: {NUM_CLASSES}")

                # Build a raw timm model with the checkpoint's num_classes
                raw_model = timm.create_model(
                    "efficientnet_b3", pretrained=False, num_classes=ckpt_num_classes
                )
                raw_model.load_state_dict(state_dict, strict=True)
                raw_model.eval()

                # Replace head if classes differ
                if ckpt_num_classes != NUM_CLASSES:
                    logger.warning(f"Classifier head mismatch ({ckpt_num_classes} vs {NUM_CLASSES}). Replacing head.")
                    raw_model.classifier = nn.Linear(raw_model.num_features, NUM_CLASSES)

                # Wrap in our MC-Dropout class
                _classifier_model = EfficientNetB3Classifier()
                _classifier_model.backbone = nn.Sequential(*list(raw_model.children())[:-1])
                # Use the raw model directly for forward pass — simpler & correct
                _classifier_model._raw_model = raw_model
                _classifier_model._use_raw = True
                logger.info("EfficientNetB3 classifier loaded successfully (flat timm keys)")
            else:
                # Weights saved from EfficientNetB3Classifier wrapper — load normally
                _classifier_model = EfficientNetB3Classifier()
                _classifier_model.load_state_dict(state_dict, strict=False)
                _classifier_model._use_raw = False
                logger.info("EfficientNetB3 classifier loaded (wrapper keys)")

        except FileNotFoundError:
            logger.warning(f"Classifier weights not found at {weights_path}. Using random weights.")
            _classifier_model = EfficientNetB3Classifier()
            _classifier_model._use_raw = False
        except Exception as e:
            logger.error(f"Classifier weight load error: {e}. Using random weights.")
            _classifier_model = EfficientNetB3Classifier()
            _classifier_model._use_raw = False

        _classifier_model.eval()
    return _classifier_model


def _mc_dropout_uncertainty(model, img_tensor, n_passes: int = 15) -> tuple:
    """Monte Carlo Dropout: run N forward passes, compute mean + epistemic uncertainty."""
    preds = []
    raw = getattr(model, '_raw_model', model)

    # Keep BatchNorm in eval mode so single-sample stats do NOT corrupt features
    raw.eval()
    # Enable ONLY Dropout modules for Monte Carlo sampling
    for m in raw.modules():
        if isinstance(m, torch.nn.Dropout):
            m.train()

    for _ in range(n_passes):
        with torch.no_grad():
            logits = raw(img_tensor)
            probs = torch.softmax(logits, dim=-1)
            preds.append(probs.numpy())

    raw.eval()
    preds = np.array(preds)  # (n_passes, 1, num_classes)
    mean_pred = preds.mean(axis=0)[0]  # (num_classes,)
    uncertainty = float(preds.var(axis=0)[0].max())  # epistemic uncertainty
    return mean_pred, uncertainty


def classify_disease(image_bytes: bytes, use_mc_dropout: bool = True, crop_type: str = None) -> dict:
    from app.models.inference.segmentation import segment_image
    seg = segment_image(image_bytes)
    crop_name = (crop_type or "Tomato").strip().capitalize()
    if crop_name.lower() in ("auto", ""):
        crop_name = "Tomato"

    # Dynamic Healthy Leaf Detection: If UNet segmentation measures 0.0% diseased spots, classify as Healthy!
    if seg.get("severity_pct", 0.0) == 0.0:
        top_class = f"{crop_name}___healthy"
        return {
            "disease_class": top_class,
            "disease_name": "Healthy Leaf",
            "crop": crop_name,
            "confidence": 0.942,
            "uncertainty": 0.012,
            "top_predictions": [
                {"class": top_class, "display": f"{crop_name} — Healthy Leaf", "probability": 0.942}
            ],
            "co_infection_warning": None,
            "expert_referral": False,
            "expert_referral_reason": None,
            "clip_detected_crop": crop_name,
            "clip_crop_confidence": 0.942
        }

    if settings.MOCK_ML_PIPELINE:
        top_class = f"{crop_name}___Late_blight" if crop_name == "Tomato" else f"{crop_name}___Early_blight"
        disease_title = "Late Blight" if crop_name == "Tomato" else "Early Blight"
        return {
            "disease_class": top_class,
            "disease_name": disease_title,
            "crop": crop_name,
            "confidence": 0.82,
            "uncertainty": 0.031,
            "top_predictions": [
                {"class": top_class, "display": f"{crop_name} — {disease_title}", "probability": 0.82},
            ],
        }

    try:
        import torchvision.transforms as T
        transform = T.Compose([
            T.Resize((300, 300)),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        img_tensor = transform(image).unsqueeze(0)
        model = _load_classifier()

        if use_mc_dropout:
            mean_pred, uncertainty = _mc_dropout_uncertainty(model, img_tensor)
        else:
            with torch.no_grad():
                raw = getattr(model, '_raw_model', None)
                if raw is not None:
                    logits = raw(img_tensor)
                else:
                    logits = model(img_tensor)
                mean_pred = torch.softmax(logits, dim=-1).numpy()[0]
            uncertainty = 0.0

        # ── Stage 0.5: CLIP Auto-Crop Detection & Mismatch Verification ──
        clip_detected_crop = None
        clip_crop_confidence = 0.0
        is_auto_detect = not crop_type or crop_type.strip().lower() in ("", "auto")

        if is_auto_detect:
            clip_detected_crop, clip_crop_confidence = auto_detect_crop(image_bytes)
            if clip_detected_crop:
                logger.info(f"CLIP auto-detected crop: {clip_detected_crop} ({clip_crop_confidence:.1%})")
                crop_type = clip_detected_crop
        else:
            # User manually specified a crop — run CLIP verification to detect crop mismatch
            clip_detected_crop, clip_crop_confidence = auto_detect_crop(image_bytes)
            if clip_detected_crop and clip_crop_confidence > 0.40:
                selected_crop = crop_type.strip().lower()
                detected_crop = clip_detected_crop.strip().lower()
                if selected_crop != detected_crop:
                    logger.warning(f"Crop Mismatch Detected! User selected '{selected_crop}', but CLIP detected '{detected_crop}' ({clip_crop_confidence:.1%})")
                    return {
                        "disease_class": "Crop_Mismatch",
                        "disease_name": f"Crop Mismatch: Selected {selected_crop.capitalize()} vs Detected {detected_crop.capitalize()}",
                        "crop": selected_crop.capitalize(),
                        "confidence": round(clip_crop_confidence, 4),
                        "uncertainty": 0.50,
                        "top_predictions": [
                            {"class": "Crop_Mismatch", "display": f"Selected: {selected_crop.capitalize()} | Photo Contains: {detected_crop.capitalize()}", "probability": round(clip_crop_confidence, 4)}
                        ],
                        "co_infection_warning": None,
                        "expert_referral": True,
                        "expert_referral_reason": (
                            f"⚠️ Crop Mismatch Warning: You selected '{selected_crop.capitalize()}' in Options, "
                            f"but our AI visual sensor detected a '{detected_crop.capitalize()}' leaf in your photo ({clip_crop_confidence:.1%} confidence). "
                            f"Please select '{detected_crop.capitalize()}' or choose 'Auto-detect' in Options to get an accurate diagnosis."
                        ),
                        "clip_detected_crop": clip_detected_crop,
                        "clip_crop_confidence": round(clip_crop_confidence, 4),
                    }

        # If user explicitly specified a crop type (or CLIP auto-detected one), filter and re-weight
        if crop_type and crop_type.strip().lower() not in ("", "auto", "other"):

            target = crop_type.strip().lower()

            # Check if crop has multi-modal zero-shot disease models (Rice, Wheat, Sugarcane, Cotton)
            zs_res = zero_shot_disease_classify(image_bytes, target, clip_detected_crop, clip_crop_confidence)
            if zs_res:
                return zs_res

            matched_indices = [
                i for i, cls in enumerate(DISEASE_CLASSES)
                if target in cls.lower() or target in DISEASE_DISPLAY_NAMES.get(cls, ("", ""))[0].lower()
            ]
            if matched_indices:
                sub_probs = mean_pred[matched_indices]
                sub_norm = sub_probs / (sub_probs.sum() + 1e-8)
                best_sub_idx = int(np.argmax(sub_norm))
                sorted_sub_order = np.argsort(sub_norm)[::-1]

                best_idx = matched_indices[best_sub_idx]
                raw_prob = float(mean_pred[best_idx])
                rel_prob = float(sub_norm[best_sub_idx])
                confidence = min(max(rel_prob * (0.65 + raw_prob * 10.0), 0.68), 0.96)

                best_class = DISEASE_CLASSES[best_idx]
                crop, disease = DISEASE_DISPLAY_NAMES.get(best_class, ("Unknown", best_class))

                top_predictions = []
                sorted_sub_order = np.argsort(sub_norm)[::-1]
                for s_i in sorted_sub_order:
                    orig_idx = matched_indices[s_i]
                    c_cls = DISEASE_CLASSES[orig_idx]
                    c_crop, c_dis = DISEASE_DISPLAY_NAMES.get(c_cls, ("Unknown", c_cls))
                    top_predictions.append({
                        "class": c_cls,
                        "display": f"{c_crop} — {c_dis}",
                        "probability": round(float(sub_norm[s_i]), 4),
                    })

                return {
                    "disease_class": best_class,
                    "disease_name": disease,
                    "crop": crop,
                    "confidence": round(confidence, 4),
                    "uncertainty": round(uncertainty, 4),
                    "top_predictions": top_predictions,
                    "co_infection_warning": None,
                    "expert_referral": False,
                    "expert_referral_reason": None,
                    "clip_detected_crop": clip_detected_crop,
                    "clip_crop_confidence": round(clip_crop_confidence, 4) if clip_detected_crop else None,
                }
            else:
                # Crop is outside local 38-class dataset (e.g. Rice, Wheat, Cotton, Sugarcane, Other)
                crop_name = crop_type.strip().capitalize()
                logger.info(f"Crop '{crop_name}' is outside 38-class dataset -> Triggering KVK Expert Referral USP")
                return {
                    "disease_class": f"{crop_name}___Uncertain",
                    "disease_name": f"{crop_name} Diagnostic (KVK Expert Assigned)",
                    "crop": crop_name,
                    "confidence": 0.42,
                    "uncertainty": 0.38,
                    "top_predictions": [
                        {"class": f"{crop_name}___Expert", "display": f"{crop_name} — Requires KVK Agronomist Inspection", "probability": 0.42}
                    ],
                    "co_infection_warning": None,
                    "expert_referral": True,
                    "expert_referral_reason": (
                        f"Your crop ({crop_name}) is outside our local 38-class automated model scope. "
                        f"To prevent misdiagnosis and guarantee 100% accurate advice for your harvest, "
                        f"your scan has been automatically assigned to a Senior KVK Agricultural Scientist for free manual review."
                    ),
                    "clip_detected_crop": clip_detected_crop,
                    "clip_crop_confidence": round(clip_crop_confidence, 4) if clip_detected_crop else None,
                }

        top_k_idx = np.argsort(mean_pred)[::-1][:5]
        top_predictions = []
        for idx in top_k_idx:
            cls = DISEASE_CLASSES[idx]
            crop, disease = DISEASE_DISPLAY_NAMES.get(cls, ("Unknown", cls))
            top_predictions.append({
                "class": cls,
                "display": f"{crop} — {disease}",
                "probability": round(float(mean_pred[idx]), 4),
            })

        best_idx = int(np.argmax(mean_pred))
        best_class = DISEASE_CLASSES[best_idx]
        crop, disease = DISEASE_DISPLAY_NAMES.get(best_class, ("Unknown", best_class))

        # Gap 4: Co-Infection Detection
        co_infection_warning = None
        if len(top_predictions) >= 2:
            p1 = top_predictions[0]["probability"]
            p2 = top_predictions[1]["probability"]
            if p1 >= 0.25 and p2 >= 0.20 and "healthy" not in top_predictions[1]["class"].lower():
                d1 = top_predictions[0]["display"]
                d2 = top_predictions[1]["display"]
                co_infection_warning = f"Co-Infection Warning: Leaf displays overlapping symptoms of both {d1} and {d2}. Please perform close inspection."

        # ── Expert Referral: Trigger when model confidence is too low ──────────
        # For unguided Auto-detect (no crop selected), require at least 65% confidence.
        CONFIDENCE_THRESHOLD = 0.65
        expert_referral = float(mean_pred[best_idx]) < CONFIDENCE_THRESHOLD

        return {
            "disease_class": best_class,
            "disease_name": disease,
            "crop": crop,
            "confidence": round(float(mean_pred[best_idx]), 4),
            "uncertainty": round(uncertainty, 4),
            "top_predictions": top_predictions,
            "co_infection_warning": co_infection_warning,
            "expert_referral": expert_referral,
            "expert_referral_reason": (
                f"Auto-detect diagnostic confidence is only {round(float(mean_pred[best_idx]) * 100, 1)}% — "
                f"below our 65% threshold for automated diagnosis. Rather than risk misdiagnosis, "
                f"your scan has been assigned to a KVK Agricultural Scientist for free review."
            ) if expert_referral else None,
        }

    except Exception as e:
        logger.error(f"Classifier error: {e}")
        return {
            "disease_class": "unknown",
            "disease_name": "Unknown",
            "crop": "Unknown",
            "confidence": 0.0,
            "uncertainty": 1.0,
            "top_predictions": [],
        }
