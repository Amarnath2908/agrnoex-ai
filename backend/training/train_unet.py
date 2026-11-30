"""
AgriGuard AI — UNet Segmentation Training Script (Kaggle-Ready)
Dataset: PlantVillage segmentation masks (or self-supervised with color thresholding)
"""
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image
import numpy as np
import os

OUTPUT_DIR = "/kaggle/working/weights"
os.makedirs(OUTPUT_DIR, exist_ok=True)
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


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


class LeafSegDataset(Dataset):
    """
    Self-supervised dataset: generates binary masks using HSV color thresholding
    to identify diseased (yellow/brown) vs healthy (green) regions.
    This is a practical proxy when manual masks are unavailable.
    """
    def __init__(self, img_dir, img_size=256):
        self.img_paths = [os.path.join(img_dir, f) for f in os.listdir(img_dir)
                          if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        self.img_size = img_size
        self.transform = transforms.Compose([transforms.Resize((img_size, img_size)), transforms.ToTensor()])

    def _make_mask(self, img_pil):
        import cv2
        img_np = np.array(img_pil)
        hsv = cv2.cvtColor(img_np, cv2.COLOR_RGB2HSV)
        # Yellow-brown disease regions: Hue 10-40, low saturation of brown
        lower_disease = np.array([8, 50, 50])
        upper_disease = np.array([40, 255, 255])
        mask = cv2.inRange(hsv, lower_disease, upper_disease)
        return mask

    def __len__(self): return len(self.img_paths)

    def __getitem__(self, idx):
        img = Image.open(self.img_paths[idx]).convert("RGB")
        mask_np = self._make_mask(img)
        img_t = self.transform(img)
        mask_t = transforms.Compose([transforms.Resize((self.img_size, self.img_size))])(
            Image.fromarray(mask_np))
        mask_t = torch.tensor(np.array(mask_t) / 255.0, dtype=torch.float32).unsqueeze(0)
        return img_t, mask_t


def dice_loss(pred, target, smooth=1e-5):
    pred = pred.view(-1)
    target = target.view(-1)
    intersection = (pred * target).sum()
    return 1 - (2. * intersection + smooth) / (pred.sum() + target.sum() + smooth)


IMG_DIR = "/kaggle/input/plantvillage-dataset/color"
BATCH_SIZE = 16
EPOCHS = 30

dataset = LeafSegDataset(IMG_DIR)
n_train = int(0.85 * len(dataset))
train_ds, val_ds = torch.utils.data.random_split(dataset, [n_train, len(dataset) - n_train])
train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True, num_workers=2)
val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=2)

model = UNet().to(DEVICE)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=3, factor=0.5)

best_val_loss = float('inf')
for epoch in range(EPOCHS):
    model.train()
    train_loss = 0
    for imgs, masks in train_loader:
        imgs, masks = imgs.to(DEVICE), masks.to(DEVICE)
        optimizer.zero_grad()
        preds = model(imgs)
        loss = dice_loss(preds, masks) + nn.BCELoss()(preds, masks)
        loss.backward()
        optimizer.step()
        train_loss += loss.item()

    model.eval()
    val_loss = 0
    with torch.no_grad():
        for imgs, masks in val_loader:
            preds = model(imgs.to(DEVICE))
            val_loss += dice_loss(preds, masks.to(DEVICE)).item()

    val_loss /= len(val_loader)
    scheduler.step(val_loss)
    print(f"Epoch {epoch+1}/{EPOCHS} | Train: {train_loss/len(train_loader):.4f} | Val: {val_loss:.4f}")

    if val_loss < best_val_loss:
        best_val_loss = val_loss
        torch.save(model.state_dict(), f"{OUTPUT_DIR}/unet_segmentation.pth")
        print("  ✓ Saved")

print(f"Done. Best val Dice loss: {best_val_loss:.4f}")
