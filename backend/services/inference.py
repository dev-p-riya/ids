"""GNN inference service.

The trained model and preprocessing artifacts (scaler, label encoder,
feature names) are NOT stored in this repository — they are produced by
the training pipeline in ``ml/`` and live under ``data/`` (git-ignored).
If they are missing, the API still starts and reports
``model_ready: false`` on ``/health``; prediction endpoints return 503
instead of crashing the whole server at import time.

Only load model/pickle artifacts you produced yourself or fully trust:
pickle deserialisation can execute arbitrary code.
"""

import os
import pickle
import sys

ML_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "ml")
if ML_PATH not in sys.path:
    sys.path.append(ML_PATH)

DATA_DIR = os.environ.get(
    "IDS_DATA_DIR",
    os.path.join(os.path.dirname(__file__), "..", "..", "data"),
)
MODEL_PATH = os.path.join(DATA_DIR, "models", "best_model.pt")
SCALER_PATH = os.path.join(DATA_DIR, "processed", "scaler.pkl")
ENCODER_PATH = os.path.join(DATA_DIR, "processed", "label_encoder.pkl")
FEATURES_PATH = os.path.join(DATA_DIR, "processed", "feature_names.pkl")

NUM_FEATURES = 78
NUM_CLASSES = 15  # BENIGN + 14 attack types


def get_severity(label: str) -> str:
    """Assign a severity level based on attack type."""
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


def clean_feature_frame(df, feature_names):
    """Align a raw flow DataFrame to the model's training features.

    - strips whitespace from column names (CIC-IDS-2017 CSVs have it)
    - adds any missing feature column as 0, drops unknown columns
    - coerces non-numeric values to NaN, then fills NaN/inf with 0
    """
    import numpy as np
    import pandas as pd

    df = df.copy()
    df.columns = df.columns.str.strip()
    for col in feature_names:
        if col not in df.columns:
            df[col] = 0
    df = df[list(feature_names)]
    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.replace([np.inf, -np.inf], np.nan).fillna(0)
    return df


class IDSInference:
    """Loads the trained GNN once and reuses it for predictions."""

    def __init__(self):
        self.model = None
        self.scaler = None
        self.encoder = None
        self.feature_names = None
        self.load_error = None
        self._load()

    @property
    def is_ready(self) -> bool:
        return self.model is not None

    def _load(self):
        missing = [p for p in (MODEL_PATH, SCALER_PATH, ENCODER_PATH,
                               FEATURES_PATH) if not os.path.exists(p)]
        if missing:
            self.load_error = (
                "Model artifacts not found (expected under data/). "
                "Run the ml/ training pipeline first — see README."
            )
            print(f"WARNING: {self.load_error} Missing: {missing}")
            return
        try:
            import torch
            from model import NodeClassificationGNN

            with open(SCALER_PATH, "rb") as f:
                self.scaler = pickle.load(f)
            with open(ENCODER_PATH, "rb") as f:
                self.encoder = pickle.load(f)
            with open(FEATURES_PATH, "rb") as f:
                self.feature_names = pickle.load(f)

            self.model = NodeClassificationGNN(
                num_features=NUM_FEATURES, num_classes=NUM_CLASSES
            )
            self.model.load_state_dict(
                torch.load(MODEL_PATH, weights_only=True,
                           map_location="cpu")
            )
            self.model.eval()
            print("Model loaded successfully!")
        except Exception as exc:  # keep API up; /health reports the state
            self.model = None
            self.load_error = f"Failed to load model artifacts: {exc}"
            print(f"WARNING: {self.load_error}")

    def predict(self, flow_data: list[dict]) -> list[dict]:
        """Predict a label + confidence for each network flow dict."""
        if not self.is_ready:
            raise RuntimeError(self.load_error or "Model is not loaded")
        if not flow_data:
            raise ValueError("No flows provided")

        import pandas as pd
        import torch
        from torch_geometric.data import Data

        df = clean_feature_frame(pd.DataFrame(flow_data),
                                 self.feature_names)
        X = self.scaler.transform(df.values)

        # Simple sequential graph: connect each flow to its neighbours.
        # (Training graphs connect flows sharing a destination port;
        # see ml/graph_builder.py — this inference graph is a
        # simplification and a known limitation.)
        num_nodes = len(X)
        edge_src = list(range(num_nodes - 1))
        edge_dst = list(range(1, num_nodes))
        edge_index = torch.tensor(
            [edge_src + edge_dst, edge_dst + edge_src], dtype=torch.long
        ).reshape(2, -1)

        graph = Data(
            x=torch.tensor(X, dtype=torch.float), edge_index=edge_index
        )
        with torch.no_grad():
            out = self.model(graph)
            probs = torch.softmax(out, dim=1)
            pred_labels = out.argmax(dim=1).numpy()
            confidences = probs.max(dim=1).values.numpy()

        results = []
        for i in range(num_nodes):
            label = str(self.encoder.classes_[pred_labels[i]])
            results.append({
                "flow_index": i,
                "prediction": label,
                "confidence": round(float(confidences[i]), 4),
                "is_attack": label != "BENIGN",
                "severity": get_severity(label),
            })
        return results


# Single shared instance imported by the routes. Construction never
# raises: missing artifacts leave is_ready=False (see /health).
ids_model = IDSInference()
