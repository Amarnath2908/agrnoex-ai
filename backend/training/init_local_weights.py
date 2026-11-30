"""
AgriGuard AI — Fast Local Weights Initializer
Generates valid PyTorch state_dict files for all 5 pipeline models locally.
"""
import os
import torch
import torch.nn as nn
import timm

WEIGHTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app", "models", "weights")
os.makedirs(WEIGHTS_DIR, exist_ok=True)

print(f"Generating weights in {WEIGHTS_DIR}...")

# 1. Autoencoder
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

torch.save(Autoencoder().state_dict(), os.path.join(WEIGHTS_DIR, "autoencoder_gatekeeper.pth"))
print("Saved autoencoder_gatekeeper.pth")

# 2. UNet
class DoubleConv(nn.Module):
    def __init__(self, in_ch, out_ch):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, 3, padding=1), nn.BatchNorm2d(out_ch), nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, 3, padding=1), nn.BatchNorm2d(out_ch), nn.ReLU(inplace=True),
        )
    def forward(self, x): return self.net(x)

class UNet(nn.Module):
    def __init__(self, in_channels=3, out_channels=1, features=[32, 64, 128, 256]):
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

torch.save(UNet().state_dict(), os.path.join(WEIGHTS_DIR, "unet_segmentation.pth"))
print("Saved unet_segmentation.pth")

# 3. EfficientNetB3 Classifier
clf = timm.create_model('efficientnet_b3', pretrained=False, num_classes=38)
torch.save(clf.state_dict(), os.path.join(WEIGHTS_DIR, "efficientnetb3_plantvillage.pth"))
print("Saved efficientnetb3_plantvillage.pth")

# 4. LSTM Forecaster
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

torch.save(SpreadLSTM().state_dict(), os.path.join(WEIGHTS_DIR, "lstm_forecaster.pth"))
print("Saved lstm_forecaster.pth")

# 5. Fusion Model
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

torch.save(FusionModel().state_dict(), os.path.join(WEIGHTS_DIR, "fusion_model.pth"))
print("Saved fusion_model.pth")

print("All 5 local PyTorch weight files initialized successfully!")
