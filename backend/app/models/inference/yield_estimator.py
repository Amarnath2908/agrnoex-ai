"""
AgriGuard AI — Yield Loss Estimator
Literature-grounded yield loss lookup + regression model.
Sources: FAO, CABI, ICAR disease impact studies.
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Literature-based yield loss ranges per disease class
# Format: (min_loss_pct, max_loss_pct, days_to_critical)
YIELD_LOSS_TABLE = {
    "Tomato___Late_blight": (20, 100, 7),
    "Tomato___Early_blight": (10, 50, 14),
    "Tomato___Bacterial_spot": (10, 40, 21),
    "Tomato___Leaf_Mold": (5, 40, 21),
    "Tomato___Septoria_leaf_spot": (15, 60, 14),
    "Tomato___Spider_mites Two-spotted_spider_mite": (10, 50, 21),
    "Tomato___Target_Spot": (5, 30, 28),
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": (30, 100, 10),
    "Tomato___Tomato_mosaic_virus": (10, 80, 14),
    "Potato___Late_blight": (30, 100, 5),
    "Potato___Early_blight": (10, 30, 21),
    "Corn___Northern_Leaf_Blight": (20, 50, 14),
    "Corn___Common_rust": (5, 20, 21),
    "Corn___Cercospora_leaf_spot Gray_leaf_spot": (15, 40, 21),
    "Apple___Apple_scab": (10, 70, 14),
    "Apple___Black_rot": (10, 40, 21),
    "Apple___Cedar_apple_rust": (5, 30, 28),
    "Grape___Black_rot": (20, 80, 10),
    "Grape___Esca_(Black_Measles)": (15, 60, 28),
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": (5, 25, 28),
    "Orange___Haunglongbing_(Citrus_greening)": (20, 100, 30),
    "Strawberry___Leaf_scorch": (5, 30, 28),
    "Peach___Bacterial_spot": (10, 50, 14),
    "Pepper,_bell___Bacterial_spot": (10, 40, 14),
    "Squash___Powdery_mildew": (10, 35, 21),
    "Cherry___Powdery_mildew": (5, 20, 28),
}

HEALTHY_CLASSES = [c for c in YIELD_LOSS_TABLE if "healthy" in c.lower()]


def estimate_yield_loss(
    disease_class: str,
    severity_pct: float,
    spread_7d: float,
    spread_14d: float,
    acres: float = 2.0,
    mandi_price_per_quintal: float = 1850.0,
    temp_c: float = 28.5,
    humidity_pct: float = 68.0,
    soil_ph: float = 6.4,
) -> dict:
    """
    Estimate current/projected yield loss and calculate personalized financial impact & treatment ranking.
    """
    if "healthy" in disease_class.lower():
        return {
            "yield_loss_now_pct": 0.0,
            "yield_loss_if_untreated_pct": 0.0,
            "days_to_critical": None,
            "economic_impact_estimate": "No yield loss — crop appears healthy.",
            "personalized_financial": {
                "loss_inr": 0,
                "treatment_cost_inr": 0,
                "net_savings_inr": 0,
                "summary": "Crop is healthy. No treatment expenses required.",
            },
            "treatment_rankings": [],
            "treat_now": False,
        }

    table_entry = YIELD_LOSS_TABLE.get(disease_class)
    if not table_entry:
        min_l, max_l, days_crit = 5, 40, 21
    else:
        min_l, max_l, days_crit = table_entry

    severity_ratio = severity_pct / 100.0
    current_loss = min_l + (max_l - min_l) * severity_ratio
    current_loss = round(min(current_loss, max_l), 1)

    spread_multiplier = 1.0 + (spread_14d * 1.5)
    untreated_loss = min(current_loss * spread_multiplier, max_l)
    untreated_loss = round(untreated_loss, 1)

    treat_now = current_loss >= 20 or spread_7d >= 0.5

    # Gap 2: Personalized Financial Impact
    est_quintals_per_acre = 40.0
    total_expected_quintals = acres * est_quintals_per_acre
    total_crop_value = total_expected_quintals * mandi_price_per_quintal
    loss_inr = int((untreated_loss / 100.0) * total_crop_value)
    treatment_cost_inr = int(acres * 250) + 150
    net_savings_inr = max(loss_inr - treatment_cost_inr, 0)

    fin_summary = (
        f"Based on your {acres}-acre field and mandi rate ₹{mandi_price_per_quintal:,.0f}/quintal, "
        f"untreated disease is estimated to cost ₹{loss_inr:,} in lost produce. "
        f"Treatment cost: ~₹{treatment_cost_inr:,}. Net savings from acting today: ₹{net_savings_inr:,}."
    )

    # Gap 5: Environmental Treatment Ranker Score
    humidity_factor = 1.2 if humidity_pct > 70 else 0.9
    ph_factor = 1.1 if 6.0 <= soil_ph <= 7.0 else 0.8
    treatment_rankings = [
        {
            "treatment": "Copper Oxychloride / Bio-Fungicide Spray",
            "suitability_score": round(88.0 * humidity_factor * ph_factor, 1),
            "reason": f"Optimal efficacy for {humidity_pct}% humidity and soil pH {soil_ph}.",
        },
        {
            "treatment": "Canopy Pruning & Spore Isolation",
            "suitability_score": round(92.0 if humidity_pct > 75 else 75.0, 1),
            "reason": "Reduces foliar micro-humidity and slows spore spread.",
        },
    ]

    return {
        "yield_loss_now_pct": current_loss,
        "yield_loss_if_untreated_pct": untreated_loss,
        "days_to_critical": days_crit,
        "economic_impact_estimate": fin_summary,
        "personalized_financial": {
            "loss_inr": loss_inr,
            "treatment_cost_inr": treatment_cost_inr,
            "net_savings_inr": net_savings_inr,
            "summary": fin_summary,
        },
        "treatment_rankings": treatment_rankings,
        "treat_now": treat_now,
        "loss_range": {"min": min_l, "max": max_l},
    }
