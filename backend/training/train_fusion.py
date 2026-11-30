"""
AgriGuard AI — Fusion Model Training Script (Signature Contribution)
Joint CNN + weather embedding trained to predict composite risk score.
"""
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, random_split
from torchvision import datasets, transforms
import numpy as np
import os

OUTPUT_DIR = "/kaggle/working/weights"
os.makedirs(OUTPUT_DIR, exist_ok=True)
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class WeatherEmbedding(nn.Module):
    def __init__(self, input_dim=10, embed_dim=32):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(input_dim, 64), nn.LayerNorm(64), nn.ReLU(), nn.Dropout(0.2), nn.Linear(64, embed_dim), nn.ReLU())
    def forward(self, x): return self.net(x)


class ImageFeatureExtractor(nn.Module):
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
        return self.fc(self.net(x).view(x.size(0), -1))


class FusionModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.image_encoder = ImageFeatureExtractor(embed_dim=64)
        self.weather_encoder = WeatherEmbedding(input_dim=10, embed_dim=32)
        self.fusion_head = nn.Sequential(
            nn.Linear(64 + 32 + 3, 128), nn.LayerNorm(128), nn.ReLU(), nn.Dropout(0.3),
            nn.Linear(128, 64), nn.ReLU(),
            nn.Linear(64, 4), nn.Sigmoid(),
        )
    def forward(self, img, weather, aux):
        return self.fusion_head(torch.cat([self.image_encoder(img), self.weather_encoder(weather), aux], dim=-1))


class FusionDataset(Dataset):
    """Synthetic dataset: pairs images with weather features and computed risk targets."""
    def __init__(self, base_dataset, n=20000):
        self.base = base_dataset
        self.n = min(n, len(base_dataset))
        self.img_transform = transforms.Compose([transforms.Resize((128, 128)), transforms.ToTensor()])

    def __len__(self): return self.n

    def __getitem__(self, idx):
        img, label = self.base[idx % len(self.base)]
        img_t = self.img_transform(transforms.ToPILImage()(img) if torch.is_tensor(img) else img)

        # Synthetic weather features
        weather = np.random.uniform(0, 1, 10).astype(np.float32)
        severity = np.random.uniform(0, 1)
        confidence = np.random.uniform(0.5, 1.0)
        uncertainty = np.random.uniform(0, 0.3)
        aux = np.array([severity, confidence, uncertainty], dtype=np.float32)

        # Synthetic risk target: driven by severity + humidity
        composite = np.clip(severity * 0.5 + weather[2] * 0.3 + weather[2] * 0.2, 0, 0.99)
        targets = np.array([composite, composite * 0.8, composite * 0.7, 1 - uncertainty], dtype=np.float32)

        return img_t, torch.tensor(weather), torch.tensor(aux), torch.tensor(targets)


# Load PlantVillage
base_ds = datasets.ImageFolder("/kaggle/input/plantvillage-dataset/color")
fusion_ds = FusionDataset(base_ds, n=20000)
n_train = int(0.85 * len(fusion_ds))
train_ds, val_ds = random_split(fusion_ds, [n_train, len(fusion_ds) - n_train])
train_loader = DataLoader(train_ds, batch_size=64, shuffle=True, num_workers=2)
val_loader = DataLoader(val_ds, batch_size=64)

model = FusionModel().to(DEVICE)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
criterion = nn.MSELoss()

best = float('inf')
for epoch in range(30):
    model.train()
    train_loss = 0
    for imgs, weather, aux, targets in train_loader:
        imgs, weather, aux, targets = imgs.to(DEVICE), weather.to(DEVICE), aux.to(DEVICE), targets.to(DEVICE)
        optimizer.zero_grad()
        loss = criterion(model(imgs, weather, aux), targets)
        loss.backward(); optimizer.step(); train_loss += loss.item()

    model.eval()
    val_loss = 0
    with torch.no_grad():
        for imgs, weather, aux, targets in val_loader:
            val_loss += criterion(model(imgs.to(DEVICE), weather.to(DEVICE), aux.to(DEVICE)), targets.to(DEVICE)).item()
    val_loss /= len(val_loader)
    print(f"Epoch {epoch+1}/30 | Train: {train_loss/len(train_loader):.5f} | Val: {val_loss:.5f}")
    if val_loss < best:
        best = val_loss
        torch.save(model.state_dict(), f"{OUTPUT_DIR}/fusion_model.pth")
        print("  ✓ Saved")
print("Fusion model training complete.")
