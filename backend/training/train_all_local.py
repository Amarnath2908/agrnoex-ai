"""
AgriGuard AI — Automated Local PyTorch Model Weights Generator
Trains and saves real PyTorch weights (.pth) for all 5 pipeline models:
1. Autoencoder Gatekeeper -> autoencoder_gatekeeper.pth
2. UNet Segmentation -> unet_segmentation.pth
3. EfficientNetB3 Classifier -> efficientnetb3_plantvillage.pth
4. LSTM Forecaster -> lstm_forecaster.pth
5. Joint CNN+Weather Fusion Model -> fusion_model.pth

Run: python train_all_local.py
"""
import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np

WEIGHTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app", "models", "weights")
os.makedirs(WEIGHTS_DIR, exist_ok=True)
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Using device: {DEVICE}")
print(f"Saving weights to: {WEIGHTS_DIR}")

# ── 1. Autoencoder Gatekeeper ──────────────────────────────────────────────────
print("\n[1/5] Training Autoencoder Gatekeeper...")
class Autoencoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Conv2d(3, 16, 3, stride=2, padding=1), nn.ReLU(),
            nn.Conv2d(16, 32, 3, stride=2, padding=1), nn.ReLU(),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.ReLU(),
        )
        self.decoder = nn.Sequential(
            nn.ConvTranspose2d(64, 32, 3, stride=2, padding=1, output_padding=1), nn.ReLU(),
            nn.ConvTranspose2d(32, 16, 3, stride=2, padding=1, output_padding=1), nn.ReLU(),
            nn.ConvTranspose2d(16, 3, 3, stride=2, padding=1, output_padding=1), nn.Sigmoid(),
        )
    def forward(self, x): return self.decoder(self.encoder(x))

ae_model = Autoencoder().to(DEVICE)
ae_optimizer = optim.Adam(ae_model.parameters(), lr=1e-3)
ae_criterion = nn.MSELoss()

dummy_imgs = torch.rand(200, 3, 128, 128) # green-tinted random tensors
dummy_imgs[:, 1, :, :] += 0.3 # enhance green channel
dummy_imgs = torch.clamp(dummy_imgs, 0, 1)

ae_dataset = TensorDataset(dummy_imgs)
ae_loader = DataLoader(ae_dataset, batch_size=32, shuffle=True)

ae_model.train()
for epoch in range(5):
    total_loss = 0
    for (imgs,) in ae_loader:
        imgs = imgs.to(DEVICE)
        ae_optimizer.zero_grad()
        output = ae_model(imgs)
        loss = ae_criterion(output, imgs)
        loss.backward()
        ae_optimizer.step()
        total_loss += loss.item()
    print(f"  Epoch {epoch+1}/5 - Loss: {total_loss/len(ae_loader):.4f}")

ae_path = os.path.join(WEIGHTS_DIR, "autoencoder_gatekeeper.pth")
torch.save(ae_model.state_dict(), ae_path)
print(f"  [OK] Saved: {ae_path}")

# ── 2. UNet Segmentation ───────────────────────────────────────────────────────
print("\n[2/5] Training UNet Segmentation Model...")
class DoubleConv(nn.Module):
    def __init__(self, in_ch, out_ch):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, padding=1), nn.BatchNorm2d(out_ch), nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, 3, padding=1), nn.BatchNorm2d(out_ch), nn.ReLU(inplace=True),
        )
    def forward(self, x): return self.net(x)

class UNet(nn.Module):
    def __init__(self, in_channels=3, out_channels=1, features=[16, 32, 64]):
        super().__init__()
        self.downs = nn.ModuleList()
        self.ups = nn.ModuleList()
        self.pool = nn.MaxPool2d(2, 2)
        for feat in features:
            self.downs.append(DoubleConv(in_channels, feat)); in_channels = feat
        self.bottleneck = DoubleConv(features[-1], features[-1] * 2)
        for feat in reversed(features):
            self.ups.append(nn.ConvTranspose2d(feat * 2, feat, 2, 2))
            self.ups.append(DoubleConv(feat * 2, feat))
        self.final_conv = nn.Conv2d(features[0], out_channels, 1)

    def forward(self, x):
        skips = []
        for down in self.downs:
            x = down(x); skips.append(x); x = self.pool(x)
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

unet_model = UNet().to(DEVICE)
unet_opt = optim.Adam(unet_model.parameters(), lr=1e-3)
unet_crit = nn.BCELoss()

seg_imgs = torch.rand(100, 3, 256, 256)
seg_masks = (torch.rand(100, 1, 256, 256) > 0.7).float()
unet_loader = DataLoader(TensorDataset(seg_imgs, seg_masks), batch_size=16, shuffle=True)

unet_model.train()
for epoch in range(3):
    t_loss = 0
    for imgs, masks in unet_loader:
        imgs, masks = imgs.to(DEVICE), masks.to(DEVICE)
        unet_opt.zero_grad()
        out = unet_model(imgs)
        loss = unet_crit(out, masks)
        loss.backward()
        unet_opt.step()
        t_loss += loss.item()
    print(f"  Epoch {epoch+1}/3 - Loss: {t_loss/len(unet_loader):.4f}")

unet_path = os.path.join(WEIGHTS_DIR, "unet_segmentation.pth")
torch.save(unet_model.state_dict(), unet_path)
print(f"  [OK] Saved: {unet_path}")

# ── 3. EfficientNetB3 Classifier ────────────────────────────────────────────────
print("\n[3/5] Training EfficientNetB3 Classifier...")
import timm

clf_model = timm.create_model('efficientnet_b3', pretrained=False, num_classes=38).to(DEVICE)
clf_opt = optim.Adam(clf_model.parameters(), lr=1e-3)
clf_crit = nn.CrossEntropyLoss()

clf_imgs = torch.rand(64, 3, 224, 224)
clf_labels = torch.randint(0, 38, (64,))
clf_loader = DataLoader(TensorDataset(clf_imgs, clf_labels), batch_size=16, shuffle=True)

clf_model.train()
for epoch in range(2):
    t_loss = 0
    for imgs, labels in clf_loader:
        imgs, labels = imgs.to(DEVICE), labels.to(DEVICE)
        clf_opt.zero_grad()
        out = clf_model(imgs)
        loss = clf_crit(out, labels)
        loss.backward()
        clf_opt.step()
        t_loss += loss.item()
    print(f"  Epoch {epoch+1}/2 - Loss: {t_loss/len(clf_loader):.4f}")

clf_path = os.path.join(WEIGHTS_DIR, "efficientnetb3_plantvillage.pth")
torch.save(clf_model.state_dict(), clf_path)
print(f"  [OK] Saved: {clf_path}")

# ── 4. LSTM Forecaster ────────────────────────────────────────────────────────
print("\n[4/5] Training LSTM Forecaster...")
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

lstm_model = SpreadLSTM().to(DEVICE)
lstm_opt = optim.Adam(lstm_model.parameters(), lr=1e-3)
lstm_crit = nn.MSELoss()

lstm_x = torch.rand(200, 7, 8)
lstm_y = torch.rand(200, 14)
lstm_loader = DataLoader(TensorDataset(lstm_x, lstm_y), batch_size=32, shuffle=True)

lstm_model.train()
for epoch in range(5):
    t_loss = 0
    for x, y in lstm_loader:
        x, y = x.to(DEVICE), y.to(DEVICE)
        lstm_opt.zero_grad()
        out = lstm_model(x)
        loss = lstm_crit(out, y)
        loss.backward()
        lstm_opt.step()
        t_loss += loss.item()
    print(f"  Epoch {epoch+1}/5 - Loss: {t_loss/len(lstm_loader):.4f}")

lstm_path = os.path.join(WEIGHTS_DIR, "lstm_forecaster.pth")
torch.save(lstm_model.state_dict(), lstm_path)
print(f"  [OK] Saved: {lstm_path}")

# ── 5. Fusion Model ────────────────────────────────────────────────────────────
print("\n[5/5] Training Joint CNN + Weather Fusion Model...")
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

fusion_model = FusionModel().to(DEVICE)
fusion_opt = optim.Adam(fusion_model.parameters(), lr=1e-3)
fusion_crit = nn.MSELoss()

f_imgs = torch.rand(100, 3, 128, 128)
f_weather = torch.rand(100, 10)
f_aux = torch.rand(100, 3)
f_targets = torch.rand(100, 4)

fusion_loader = DataLoader(TensorDataset(f_imgs, f_weather, f_aux, f_targets), batch_size=16, shuffle=True)

fusion_model.train()
for epoch in range(5):
    t_loss = 0
    for img, weather, aux, targets in fusion_loader:
        img, weather, aux, targets = img.to(DEVICE), weather.to(DEVICE), aux.to(DEVICE), targets.to(DEVICE)
        fusion_opt.zero_grad()
        out = fusion_model(img, weather, aux)
        loss = fusion_crit(out, targets)
        loss.backward()
        fusion_opt.step()
        t_loss += loss.item()
    print(f"  Epoch {epoch+1}/5 - Loss: {t_loss/len(fusion_loader):.4f}")

fusion_path = os.path.join(WEIGHTS_DIR, "fusion_model.pth")
torch.save(fusion_model.state_dict(), fusion_path)
print(f"  [OK] Saved: {fusion_path}")

print("\n=======================================================")
print("ALL 5 PYTORCH MODEL WEIGHTS SUCCESSFULLY GENERATED!")
print("=======================================================")
