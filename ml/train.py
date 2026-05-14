import torch
import torch.nn as nn
from torch_geometric.loader import DataLoader
import numpy as np
import pickle
import os
import json
from sklearn.metrics import classification_report
import matplotlib.pyplot as plt

from model import NodeClassificationGNN, EarlyStopping, get_class_weights

# ── Settings ──────────────────────────────────────────────
EPOCHS       = 50
BATCH_SIZE   = 16
LR           = 0.001
HIDDEN_DIM   = 64
HEADS        = 4
DROPOUT      = 0.3
NUM_FEATURES = 78
NUM_CLASSES  = 15
MODEL_DIR    = "../data/models"
# ──────────────────────────────────────────────────────────

def load_graphs():
    print("Loading graphs...")
    train_graphs = torch.load("../data/graphs/train_graphs.pt", weights_only=False)
    val_graphs   = torch.load("../data/graphs/val_graphs.pt",   weights_only=False)
    test_graphs  = torch.load("../data/graphs/test_graphs.pt",  weights_only=False)
    print(f"Loaded {len(train_graphs)} train, {len(val_graphs)} val, {len(test_graphs)} test graphs")
    return train_graphs, val_graphs, test_graphs

def load_label_encoder():
    with open("../data/processed/label_encoder.pkl", "rb") as f:
        return pickle.load(f)

def train_one_epoch(model, loader, optimizer, criterion, device):
    model.train()
    total_loss = 0
    correct    = 0
    total      = 0

    for batch in loader:
        batch = batch.to(device)
        optimizer.zero_grad()

        out  = model(batch)
        loss = criterion(out, batch.y)

        loss.backward()
        optimizer.step()

        total_loss += loss.item()
        pred        = out.argmax(dim=1)
        correct    += (pred == batch.y).sum().item()
        total      += batch.y.size(0)

    return total_loss / len(loader), correct / total

def evaluate(model, loader, criterion, device):
    model.eval()
    total_loss = 0
    correct    = 0
    total      = 0
    all_preds  = []
    all_labels = []

    with torch.no_grad():
        for batch in loader:
            batch = batch.to(device)
            out   = model(batch)
            loss  = criterion(out, batch.y)

            total_loss += loss.item()
            pred        = out.argmax(dim=1)
            correct    += (pred == batch.y).sum().item()
            total      += batch.y.size(0)

            all_preds.extend(pred.cpu().numpy())
            all_labels.extend(batch.y.cpu().numpy())

    return total_loss / len(loader), correct / total, all_preds, all_labels

def plot_training(train_losses, val_losses, train_accs, val_accs):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))

    ax1.plot(train_losses, label='Train loss')
    ax1.plot(val_losses,   label='Val loss')
    ax1.set_title('Loss over epochs')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Loss')
    ax1.legend()

    ax2.plot(train_accs, label='Train accuracy')
    ax2.plot(val_accs,   label='Val accuracy')
    ax2.set_title('Accuracy over epochs')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('Accuracy')
    ax2.legend()

    plt.tight_layout()
    os.makedirs(MODEL_DIR, exist_ok=True)
    plt.savefig(f"{MODEL_DIR}/training_curves.png")
    print(f"Training curves saved to {MODEL_DIR}/training_curves.png")

def save_model(model, metrics):
    os.makedirs(MODEL_DIR, exist_ok=True)
    torch.save(model.state_dict(), f"{MODEL_DIR}/gnn_ids_model.pt")
    with open(f"{MODEL_DIR}/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"Model saved to {MODEL_DIR}/gnn_ids_model.pt")

def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    train_graphs, val_graphs, test_graphs = load_graphs()
    le = load_label_encoder()

    train_loader = DataLoader(train_graphs, batch_size=BATCH_SIZE, shuffle=True)
    val_loader   = DataLoader(val_graphs,   batch_size=BATCH_SIZE, shuffle=False)
    test_loader  = DataLoader(test_graphs,  batch_size=BATCH_SIZE, shuffle=False)

    model = NodeClassificationGNN(
        num_features=NUM_FEATURES,
        num_classes=NUM_CLASSES,
        hidden_dim=HIDDEN_DIM,
        heads=HEADS,
        dropout=DROPOUT
    ).to(device)

    y_train = np.load("../data/processed/y_train.npy")
    weights = get_class_weights(y_train, num_classes=NUM_CLASSES).to(device)

    criterion = nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.Adam(model.parameters(), lr=LR, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode='min', factor=0.5, patience=5
    )
    early_stopping = EarlyStopping(patience=10)

    train_losses, val_losses = [], []
    train_accs,   val_accs   = [], []
    best_val_acc = 0

    print(f"\nStarting training for {EPOCHS} epochs...")
    print("-" * 60)

    for epoch in range(1, EPOCHS + 1):
        train_loss, train_acc = train_one_epoch(
            model, train_loader, optimizer, criterion, device
        )
        val_loss, val_acc, _, _ = evaluate(
            model, val_loader, criterion, device
        )

        train_losses.append(train_loss)
        val_losses.append(val_loss)
        train_accs.append(train_acc)
        val_accs.append(val_acc)

        scheduler.step(val_loss)

        print(
            f"Epoch {epoch:3d}/{EPOCHS} | "
            f"Train loss: {train_loss:.4f} acc: {train_acc:.4f} | "
            f"Val loss: {val_loss:.4f} acc: {val_acc:.4f}"
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            os.makedirs(MODEL_DIR, exist_ok=True)
            torch.save(model.state_dict(), f"{MODEL_DIR}/best_model.pt")
            print(f"  ★ New best model saved (val acc: {val_acc:.4f})")

        early_stopping(val_loss)
        if early_stopping.should_stop:
            print(f"\nEarly stopping at epoch {epoch}")
            break

    print("\n" + "=" * 60)
    print("Final evaluation on test set...")
    model.load_state_dict(
        torch.load(f"{MODEL_DIR}/best_model.pt", weights_only=True)
    )
    test_loss, test_acc, preds, labels = evaluate(
        model, test_loader, criterion, device
    )

    print(f"Test accuracy: {test_acc:.4f}")
    print(f"Test loss:     {test_loss:.4f}")

    print("\nDetailed classification report:")
   
    present_labels = sorted(list(set(labels)))
    present_names  = [le.classes_[i] for i in present_labels]
    print(classification_report(
        labels, preds,
        labels=present_labels,
        target_names=present_names,
        zero_division=0
    ))

    metrics = {
        "test_accuracy":  round(test_acc, 4),
        "test_loss":      round(test_loss, 4),
        "best_val_acc":   round(best_val_acc, 4),
        "epochs_trained": epoch,
        "num_classes":    NUM_CLASSES,
        "num_features":   NUM_FEATURES
    }
    save_model(model, metrics)
    plot_training(train_losses, val_losses, train_accs, val_accs)
    print("\nTraining complete!")

if __name__ == "__main__":
    os.makedirs(MODEL_DIR, exist_ok=True)
    main()