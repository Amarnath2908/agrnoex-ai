"""
AgriGuard AI — Autoencoder Gatekeeper Training Script
Trains reconstruction-error autoencoder on PlantVillage leaf images.
Low reconstruction error = "leaf-like" image → passes gatekeeper.
High reconstruction error = random/non-leaf image → rejected.
"""
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
import os

OUTPUT_DIR = "/kaggle/working/weights"
os.makedirs(OUTPUT_DIR, exist_ok=True)
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
IMG_SIZE = 128
BATCH_SIZE = 64
EPOCHS = 30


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


transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.RandomHorizontalFlip(),
    transforms.ToTensor(),
])

dataset = datasets.ImageFolder("/kaggle/input/plantvillage-dataset/color", transform=transform)
loader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True, num_workers=4)

model = Autoencoder().to(DEVICE)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
criterion = nn.MSELoss()

best_loss = float('inf')
for epoch in range(EPOCHS):
    total_loss = 0
    for imgs, _ in loader:
        imgs = imgs.to(DEVICE)
        optimizer.zero_grad()
        recon = model(imgs)
        loss = criterion(recon, imgs)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()

    avg = total_loss / len(loader)
    print(f"Epoch {epoch+1}/{EPOCHS} | Recon Loss: {avg:.5f}")
    if avg < best_loss:
        best_loss = avg
        torch.save(model.state_dict(), f"{OUTPUT_DIR}/autoencoder_gatekeeper.pth")

print(f"Autoencoder trained. Best recon loss on leaf images: {best_loss:.5f}")
print("Threshold for gatekeeper: images with MSE > 0.15 are rejected as non-leaf.")
