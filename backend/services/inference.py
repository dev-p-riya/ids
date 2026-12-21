import torch
import numpy as np
import pickle
import os
import sys

# Add ml folder to path so we can import our model
ML_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'ml')
sys.path.append(ML_PATH)

from model import NodeClassificationGNN

MODEL_PATH    = os.path.join(ML_PATH, '..', 'data', 'models', 'best_model.pt')
SCALER_PATH   = os.path.join(ML_PATH, '..', 'data', 'processed', 'scaler.pkl')
ENCODER_PATH  = os.path.join(ML_PATH, '..', 'data', 'processed', 'label_encoder.pkl')
FEATURES_PATH = os.path.join(ML_PATH, '..', 'data', 'processed', 'feature_names.pkl')

NUM_FEATURES = 78
NUM_CLASSES  = 15


class IDSInference:
    """
    Loads the trained GNN model once when the server starts
    and keeps it in memory for fast predictions.
    
    Why load once? Loading a model from disk takes a few seconds.
    If we loaded it on every request the server would be very slow.
    Instead we load it once at startup and reuse it.
    """

    def __init__(self):
        self.model   = None
        self.scaler  = None
        self.encoder = None
        self.feature_names = None
        self.device  = torch.device("cpu")
        self._load()

    def _load(self):
        print("Loading IDS model...")

        # Load scaler and encoder
        with open(SCALER_PATH,   "rb") as f:
            self.scaler  = pickle.load(f)
        with open(ENCODER_PATH,  "rb") as f:
            self.encoder = pickle.load(f)
        with open(FEATURES_PATH, "rb") as f:
            self.feature_names = pickle.load(f)

        # Load GNN model
        self.model = NodeClassificationGNN(
            num_features=NUM_FEATURES,
            num_classes=NUM_CLASSES
        ).to(self.device)

        self.model.load_state_dict(
            torch.load(MODEL_PATH, weights_only=True, map_location=self.device)
        )
        self.model.eval()
        print("Model loaded successfully!")

    def predict(self, flow_data: list[dict]) -> list[dict]:
        """
        Takes a list of network flow records (as dicts),
        runs them through the GNN, returns predictions.

        flow_data: list of dicts where each dict is one network flow
                   with the same columns as our training data
        returns:   list of dicts with prediction and confidence
        """
        import pandas as pd
        from torch_geometric.data import Data

        # Convert to DataFrame
        df = pd.DataFrame(flow_data)

        # Strip column name spaces
        df.columns = df.columns.str.strip()

        # Keep only the features the model was trained on
        for col in self.feature_names:
            if col not in df.columns:
                df[col] = 0  # fill missing columns with 0

        df = df[self.feature_names]

        # Handle missing/infinite values
        df = df.replace([float('inf'), float('-inf')], 0)
        df = df.fillna(0)

        # Scale features
        X = self.scaler.transform(df.values)

        # Build a simple graph — connect each flow to the next
        num_nodes = len(X)
        edge_src  = list(range(num_nodes - 1))
        edge_dst  = list(range(1, num_nodes))
        # Add reverse edges
        edge_src += edge_dst
        edge_dst += list(range(num_nodes - 1))

        x_tensor     = torch.tensor(X, dtype=torch.float)
        edge_index   = torch.tensor([edge_src, edge_dst], dtype=torch.long)

        graph = Data(x=x_tensor, edge_index=edge_index)

        # Run inference
        with torch.no_grad():
            out         = self.model(graph)
            probs       = torch.softmax(out, dim=1)
            pred_labels = out.argmax(dim=1).numpy()
            confidences = probs.max(dim=1).values.numpy()

        # Decode predictions back to label names
        results = []
        for i in range(num_nodes):
            label      = self.encoder.classes_[pred_labels[i]]
            confidence = float(confidences[i])
            is_attack  = label != "BENIGN"

            results.append({
                "flow_index":  i,
                "prediction":  label,
                "confidence":  round(confidence, 4),
                "is_attack":   is_attack,
                "severity":    get_severity(label)
            })

        return results


def get_severity(label: str) -> str:
    """Assign severity level based on attack type."""
    if label == "BENIGN":
        return "none"
    high = ["DDoS", "DoS Hulk", "DoS GoldenEye", "DoS slowloris",
            "DoS Slowhttptest", "Heartbleed"]
    medium = ["Bot", "Infiltration", "Web Attack - Brute Force",
              "Web Attack - XSS", "Web Attack - Sql Injection"]
    if any(h in label for h in high):
        return "high"
    if any(m in label for m in medium):
        return "medium"
    return "low"


# Create a single global instance
# This gets imported by the routes
ids_model = IDSInference()