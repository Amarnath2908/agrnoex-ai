"""
AgriGuard AI — LSTM Spread Forecaster Training Script (Kaggle-Ready)
Uses physically-plausible synthetic dataset (humidity/rainfall-driven logistic growth).
Explicit assumption: real spread-labeled data unavailable, so we simulate epidemiologically-grounded spread curves.

Run on Kaggle CPU (no GPU needed, fast) — ~15 minutes
"""
import torch
import torch.nn as nn
import numpy as np
from torch.utils.data import DataLoader, TensorDataset
import json, os

OUTPUT_DIR = "/kaggle/working/weights"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Synthetic Data Generation ─────────────────────────────────────────────────
def generate_synthetic_sample():
    """
    Generates one (features, targets) pair.
    features: (7, 8) — 7 days of weather + soil + severity
    targets: (14,) — daily spread probabilities

    Epidemiological model: Logistic growth dS/dt = r*S*(1-S/K)
    Growth rate r driven by humidity, temperature, rainfall.
    This is disclosed as a modeling assumption, not hidden.
    """
    # Random weather conditions
    base_temp = np.random.uniform(15, 35)     # degrees C
    base_humidity = np.random.uniform(40, 95) # %
    base_rain = np.random.uniform(0, 25)      # mm/day
    base_wind = np.random.uniform(5, 30)      # km/h
    init_severity = np.random.uniform(2, 60)  # % leaf affected
    soil_ph = np.random.uniform(5.0, 8.0)
    soil_moisture = np.random.uniform(0.1, 0.7)
    soil_oc = np.random.uniform(5, 30)

    features = []
    for i in range(7):
        temp = base_temp + np.random.normal(0, 2)
        humidity = base_humidity + np.random.normal(0, 5)
        rain = max(0, base_rain + np.random.normal(0, 3))
        wind = max(0, base_wind + np.random.normal(0, 3))
        features.append([
            np.clip(temp, 0, 50) / 50.0,
            np.clip(humidity, 0, 100) / 100.0,
            np.clip(rain, 0, 50) / 50.0,
            np.clip(wind, 0, 60) / 60.0,
            init_severity / 100.0,
            soil_moisture,
            (soil_ph - 3.5) / 7.0,
            i / 365.0,
        ])

    # Growth rate model:
    # r increases with humidity, moderate temperature (20-27°C optimal), rainfall
    r = 0.02
    r += (base_humidity / 100.0) * 0.15
    r += max(0, (1 - abs(base_temp - 23) / 15)) * 0.08
    r += min(base_rain / 25.0, 1.0) * 0.05
    r -= (base_wind / 60.0) * 0.02  # wind disperses but also spreads
    r = np.clip(r, 0.01, 0.30)

    K = 95.0
    S = init_severity
    targets = []
    for _ in range(14):
        S = S + r * S * (1 - S / K)
        S = np.clip(S, 0, K)
        # Add noise + convert to spread PROBABILITY (not just severity)
        prob = S / 100.0 + np.random.normal(0, 0.02)
        prob = np.clip(prob, 0, 0.99)
        targets.append(prob)

    return np.array(features, dtype=np.float32), np.array(targets, dtype=np.float32)


print("Generating synthetic training dataset...")
N_TRAIN = 50000
N_VAL = 10000

X_train = np.zeros((N_TRAIN, 7, 8), dtype=np.float32)
y_train = np.zeros((N_TRAIN, 14), dtype=np.float32)
for i in range(N_TRAIN):
    X_train[i], y_train[i] = generate_synthetic_sample()
    if i % 10000 == 0: print(f"  Generated {i}/{N_TRAIN}")

X_val = np.zeros((N_VAL, 7, 8), dtype=np.float32)
y_val = np.zeros((N_VAL, 14), dtype=np.float32)
for i in range(N_VAL):
    X_val[i], y_val[i] = generate_synthetic_sample()

# ── Model ────────────────────────────────────────────────────────────────────
class SpreadLSTM(nn.Module):
    def __init__(self, input_size=8, hidden_size=64, num_layers=2, forecast_len=14, dropout=0.2):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=dropout)
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Sequential(
            nn.Linear(hidden_size, 32), nn.ReLU(), nn.Dropout(0.1),
            nn.Linear(32, forecast_len), nn.Sigmoid(),
        )

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.fc(self.dropout(out[:, -1, :]))


# ── Training ──────────────────────────────────────────────────────────────────
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
BATCH_SIZE = 256
EPOCHS = 40
LR = 1e-3

train_ds = TensorDataset(torch.tensor(X_train), torch.tensor(y_train))
val_ds = TensorDataset(torch.tensor(X_val), torch.tensor(y_val))
train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True)
val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE)

model = SpreadLSTM().to(DEVICE)
criterion = nn.MSELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=LR)
scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=5, factor=0.5)

best_val_loss = float('inf')
for epoch in range(EPOCHS):
    model.train()
    train_loss = 0
    for X, y in train_loader:
        X, y = X.to(DEVICE), y.to(DEVICE)
        optimizer.zero_grad()
        loss = criterion(model(X), y)
        loss.backward()
        optimizer.step()
        train_loss += loss.item()

    model.eval()
    val_loss = 0
    with torch.no_grad():
        for X, y in val_loader:
            val_loss += criterion(model(X.to(DEVICE)), y.to(DEVICE)).item()

    val_loss /= len(val_loader)
    scheduler.step(val_loss)
    print(f"Epoch {epoch+1}/{EPOCHS} | Train MSE: {train_loss/len(train_loader):.5f} | Val MSE: {val_loss:.5f}")

    if val_loss < best_val_loss:
        best_val_loss = val_loss
        torch.save(model.state_dict(), f"{OUTPUT_DIR}/lstm_forecaster.pth")
        print("  ✓ Saved best model")

print(f"\nBest validation MSE: {best_val_loss:.5f}")
print("NOTE: Model trained on physically-plausible synthetic data (logistic growth model).")
print("This is disclosed as a modeling assumption. Real spread-labeled field data would improve accuracy.")
