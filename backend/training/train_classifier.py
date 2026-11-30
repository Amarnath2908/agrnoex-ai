"""
AgriGuard AI — EfficientNetB3 Classifier Training Script (Kaggle-Ready)
Dataset: PlantVillage (38 classes, ~87k images)
Run on Kaggle with P100/T4 GPU (~3-4 hours)

Usage: python train_classifier.py
"""
import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms
import timm
import numpy as np
from sklearn.metrics import classification_report, confusion_matrix
import json

# ── Config ──────────────────────────────────────────────────────────────────
DATASET_DIR = "/kaggle/input/plantvillage-dataset/color"
OUTPUT_DIR = "/kaggle/working/weights"
NUM_CLASSES = 38
BATCH_SIZE = 32
EPOCHS = 25
LR = 3e-4
IMG_SIZE = 300
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Data Augmentation ────────────────────────────────────────────────────────
train_transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomVerticalFlip(),
    transforms.RandomRotation(30),
    transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.2),
    transforms.RandomAffine(degrees=0, translate=(0.1, 0.1)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])
val_transform = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

# ── Dataset ──────────────────────────────────────────────────────────────────
print("Loading PlantVillage dataset...")
full_dataset = datasets.ImageFolder(root=DATASET_DIR, transform=train_transform)
class_names = full_dataset.classes
print(f"Classes: {len(class_names)}, Total images: {len(full_dataset)}")

# Save class mapping
with open(f"{OUTPUT_DIR}/class_names.json", "w") as f:
    json.dump(class_names, f)

# 70/15/15 split
n_train = int(0.70 * len(full_dataset))
n_val = int(0.15 * len(full_dataset))
n_test = len(full_dataset) - n_train - n_val
train_ds, val_ds, test_ds = random_split(full_dataset, [n_train, n_val, n_test],
                                          generator=torch.Generator().manual_seed(42))

# Validation uses different transform
val_ds.dataset.transform = val_transform
test_ds.dataset.transform = val_transform

train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True, num_workers=4, pin_memory=True)
val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=4)
test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=4)

# ── Model ────────────────────────────────────────────────────────────────────
print("Building EfficientNetB3...")
model = timm.create_model('efficientnet_b3', pretrained=True, num_classes=NUM_CLASSES)
model = model.to(DEVICE)

# ── Training ─────────────────────────────────────────────────────────────────
criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
optimizer = optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)

best_val_acc = 0.0
history = []

for epoch in range(EPOCHS):
    # Train
    model.train()
    train_loss, train_correct = 0, 0
    for imgs, labels in train_loader:
        imgs, labels = imgs.to(DEVICE), labels.to(DEVICE)
        optimizer.zero_grad()
        outputs = model(imgs)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()
        train_loss += loss.item()
        train_correct += (outputs.argmax(1) == labels).sum().item()

    scheduler.step()

    # Validate
    model.eval()
    val_loss, val_correct = 0, 0
    with torch.no_grad():
        for imgs, labels in val_loader:
            imgs, labels = imgs.to(DEVICE), labels.to(DEVICE)
            outputs = model(imgs)
            val_loss += criterion(outputs, labels).item()
            val_correct += (outputs.argmax(1) == labels).sum().item()

    train_acc = train_correct / len(train_ds)
    val_acc = val_correct / len(val_ds)
    print(f"Epoch {epoch+1}/{EPOCHS} | Train: {train_acc:.3f} | Val: {val_acc:.3f}")

    history.append({'epoch': epoch+1, 'train_acc': train_acc, 'val_acc': val_acc})

    if val_acc > best_val_acc:
        best_val_acc = val_acc
        torch.save(model.state_dict(), f"{OUTPUT_DIR}/efficientnetb3_plantvillage.pth")
        print(f"  ✓ Best model saved (val_acc={val_acc:.4f})")

# ── Test Evaluation ───────────────────────────────────────────────────────────
print("\nEvaluating on test set...")
model.load_state_dict(torch.load(f"{OUTPUT_DIR}/efficientnetb3_plantvillage.pth"))
model.eval()
all_preds, all_labels = [], []
with torch.no_grad():
    for imgs, labels in test_loader:
        imgs = imgs.to(DEVICE)
        preds = model(imgs).argmax(1).cpu().numpy()
        all_preds.extend(preds)
        all_labels.extend(labels.numpy())

print(classification_report(all_labels, all_preds, target_names=class_names))
with open(f"{OUTPUT_DIR}/test_report.json", "w") as f:
    json.dump(history, f)

print(f"\nBest validation accuracy: {best_val_acc:.4f}")
print(f"Weights saved to: {OUTPUT_DIR}/efficientnetb3_plantvillage.pth")
