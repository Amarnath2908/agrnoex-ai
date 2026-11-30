"""
AgriGuard AI — Pre-Symptomatic Outbreak Risk Neural Network Trainer
Trains a PyTorch model on micro-climate telemetry (Humidity, Temp, Dew Point, Soil Moisture, Leaf Wetness Duration)
to forecast fungal/bacterial disease outbreak probability 7 days BEFORE visible leaf symptoms appear.
"""

import os
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np

OUTPUT_DIR = "app/models/weights"
os.makedirs(OUTPUT_DIR, exist_ok=True)
MODEL_PATH = os.path.join(OUTPUT_DIR, "presymptomatic_outbreak_model.pth")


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


def generate_synthetic_telemetry_dataset(num_samples=2000):
    """
    Simulate micro-climate telemetry features:
    [avg_humidity_7d, max_temp, min_temp, rainfall_7d, soil_moisture, leaf_wetness_hours, temp_humidity_index, crop_susceptibility]
    Label: Outbreak Risk (0.0 to 1.0)
    """
    np.random.seed(42)
    humidity = np.random.uniform(40.0, 98.0, (num_samples, 1))
    temp_max = np.random.uniform(20.0, 42.0, (num_samples, 1))
    temp_min = np.random.uniform(10.0, 28.0, (num_samples, 1))
    rainfall = np.random.uniform(0.0, 120.0, (num_samples, 1))
    soil_moisture = np.random.uniform(0.1, 0.9, (num_samples, 1))
    leaf_wetness = np.random.uniform(0.0, 24.0, (num_samples, 1))
    thi = 0.8 * temp_max + (humidity / 100.0) * (temp_max - 14.3) + 46.4
    crop_susceptibility = np.random.uniform(0.3, 1.0, (num_samples, 1))

    X = np.hstack([humidity, temp_max, temp_min, rainfall, soil_moisture, leaf_wetness, thi, crop_susceptibility])

    # Physics-informed epidemiological rule: High humidity (>80%) + leaf wetness (>8h) + mild temp (22-30C) -> high risk
    risk = (
        0.35 * (humidity > 80).astype(float) +
        0.30 * (leaf_wetness > 8.0).astype(float) +
        0.20 * ((temp_max >= 22) & (temp_max <= 32)).astype(float) +
        0.15 * (rainfall > 20.0).astype(float)
    )
    risk = np.clip(risk + np.random.normal(0, 0.05, risk.shape), 0.0, 1.0)

    return torch.tensor(X, dtype=torch.float32), torch.tensor(risk, dtype=torch.float32)


def train_model():
    print(">>> Training Pre-Symptomatic Outbreak Risk Neural Network...")
    X, y = generate_synthetic_telemetry_dataset()
    model = PreSymptomaticOutbreakNet(input_dim=8)
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.005)

    model.train()
    for epoch in range(150):
        optimizer.zero_grad()
        preds = model(X)
        loss = criterion(preds, y)
        loss.backward()
        optimizer.step()

        if (epoch + 1) % 30 == 0:
            print(f"Epoch {epoch+1}/150 — Outbreak Risk Loss: {loss.item():.4f}")

    torch.save(model.state_dict(), MODEL_PATH)
    print(f"[OK] Saved Pre-Symptomatic Risk Model to {MODEL_PATH}")


if __name__ == "__main__":
    train_model()
