"""
AgriGuard / Agronex AI — Urgency Scoring Model Trainer
Generates 5,000 domain-grounded synthetic training samples and trains an XGBoost Regressor / Classifier.
Saves model weights to app/models/weights/urgency_model.pkl.
"""

import os
import pickle
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

OUTPUT_DIR = "app/models/weights"
os.makedirs(OUTPUT_DIR, exist_ok=True)
MODEL_PATH = os.path.join(OUTPUT_DIR, "urgency_model.pkl")

# Fast-spreading disease classes (blight, rust, mildew, rot)
FAST_SPREAD_CLASSES = [0, 1, 2, 4, 7, 8, 9, 10, 11, 14, 15, 17, 18, 20, 21, 24, 25, 27, 28, 30, 31, 33, 34, 35, 36, 37]

def generate_synthetic_urgency_data(num_samples=5000):
    np.random.seed(42)

    disease_class = np.random.randint(0, 38, size=num_samples)
    severity_pct = np.random.uniform(0.0, 100.0, size=num_samples)
    spread_7d = np.random.uniform(0.0, 1.0, size=num_samples)
    spread_14d = np.clip(spread_7d + np.random.uniform(0.0, 0.3, size=num_samples), 0.0, 1.0)
    current_humidity = np.random.uniform(30.0, 100.0, size=num_samples)
    rainfall_7d = np.random.uniform(0.0, 150.0, size=num_samples)
    soil_ph = np.random.uniform(4.5, 8.5, size=num_samples)
    co_infection = np.random.choice([0, 1], p=[0.85, 0.15], size=num_samples)

    urgency_scores = []

    for i in range(num_samples):
        sev = severity_pct[i]
        spr7 = spread_7d[i]
        hum = current_humidity[i]
        rain = rainfall_7d[i]
        cls_idx = disease_class[i]
        co_inf = co_infection[i]

        # Domain rules
        score = (sev * 0.35) + (spr7 * 35.0) + ((hum / 100.0) * 15.0) + (min(rain, 50.0) / 50.0 * 10.0)

        # Boosts
        if co_inf == 1:
            score += 15.0
        if cls_idx in FAST_SPREAD_CLASSES:
            score += 10.0
        if sev > 60 and spr7 > 0.7 and hum > 80 and rain > 20:
            score = max(score, 85.0)

        # Add Gaussian noise for realism
        score += np.random.normal(0, 5.0)
        score = np.clip(score, 0.0, 100.0)
        urgency_scores.append(score)

    X = pd.DataFrame({
        'disease_class_encoded': disease_class,
        'severity_percent': severity_pct,
        'spread_probability_7day': spread_7d,
        'spread_probability_14day': spread_14d,
        'current_humidity': current_humidity,
        'rainfall_forecast_7day': rainfall_7d,
        'soil_ph': soil_ph,
        'co_infection_flag': co_infection,
    })

    y = np.array(urgency_scores)
    return X, y

def train_urgency_model():
    print(">>> Training Urgency Scoring Model (XGBoost)...")
    X, y = generate_synthetic_urgency_data(5000)

    # 70% train, 15% val, 15% test
    n_train = int(len(X) * 0.70)
    n_val = int(len(X) * 0.15)

    X_train, y_train = X.iloc[:n_train], y[:n_train]
    X_val, y_val = X.iloc[n_train:n_train+n_val], y[n_train:n_train+n_val]
    X_test, y_test = X.iloc[n_train+n_val:], y[n_train+n_val:]

    model = XGBRegressor(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=5,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42
    )

    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)

    train_rmse = np.sqrt(np.mean((model.predict(X_train) - y_train)**2))
    test_rmse = np.sqrt(np.mean((model.predict(X_test) - y_test)**2))

    print(f"XGBoost Urgency Model Train RMSE: {train_rmse:.2f}")
    print(f"XGBoost Urgency Model Test RMSE: {test_rmse:.2f}")

    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)

    print(f"[OK] Urgency model saved to {MODEL_PATH}")

if __name__ == "__main__":
    train_urgency_model()
