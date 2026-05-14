import torch
import torch.nn as nn
from torch_geometric.loader import DataLoader
import numpy as np
import pickle
import json
from sklearn.metrics import classification_report
from model import NodeClassificationGNN, get_class_weights


MODEL_DIR    = "../data/models"
NUM_FEATURES = 78
NUM_CLASSES  = 15


def load_label_encoder():
    with open("../data/processed/label_encoder.pkl", "rb") as f:
        return pickle.load(f)


def main():
    print("Starting evaluation...")

    device      = torch.device("cpu")
    le          = load_label_encoder()

    print("Loading test graphs...")
    test_graphs = torch.load(
        "../data/graphs/test_graphs.pt",
        weights_only=False
    )
    print(f"Loaded {len(test_graphs)} test graphs")

    test_loader = DataLoader(test_graphs, batch_size=16, shuffle=False)

    print("Loading model...")
    model = NodeClassificationGNN(
        num_features=NUM_FEATURES,
        num_classes=NUM_CLASSES
    ).to(device)

    model.load_state_dict(
        torch.load(f"{MODEL_DIR}/best_model.pt", weights_only=True)
    )
    model.eval()
    print("Model loaded successfully")

    y_train   = np.load("../data/processed/y_train.npy")
    weights   = get_class_weights(y_train, num_classes=NUM_CLASSES).to(device)
    criterion = nn.CrossEntropyLoss(weight=weights)

    total_loss = 0
    correct    = 0
    total      = 0
    all_preds  = []
    all_labels = []

    print("Running inference on test set...")
    with torch.no_grad():
        for i, batch in enumerate(test_loader):
            batch = batch.to(device)
            out   = model(batch)
            loss  = criterion(out, batch.y)

            total_loss += loss.item()
            pred        = out.argmax(dim=1)
            correct    += (pred == batch.y).sum().item()
            total      += batch.y.size(0)

            all_preds.extend(pred.cpu().numpy())
            all_labels.extend(batch.y.cpu().numpy())
            print(f"  Batch {i+1}/{len(test_loader)} done")

    test_acc  = correct / total
    test_loss = total_loss / len(test_loader)

    print(f"\nTest accuracy: {test_acc:.4f}")
    print(f"Test loss:     {test_loss:.4f}")

    present_labels = sorted(list(set(all_labels)))
    present_names  = [le.classes_[i] for i in present_labels]

    print("\nDetailed classification report:")
    print(classification_report(
        all_labels, all_preds,
        labels=present_labels,
        target_names=present_names,
        zero_division=0
    ))

    metrics = {
        "test_accuracy": round(test_acc, 4),
        "test_loss":     round(test_loss, 4),
        "num_classes":   NUM_CLASSES,
        "num_features":  NUM_FEATURES
    }
    with open(f"{MODEL_DIR}/metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    print("Metrics saved to", MODEL_DIR + "/metrics.json")
    print("\nEvaluation complete!")


if __name__ == "__main__":
    main()