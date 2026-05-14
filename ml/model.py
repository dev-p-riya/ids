import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATConv, global_mean_pool
from torch_geometric.nn import BatchNorm
import numpy as np
from sklearn.utils.class_weight import compute_class_weight


class IntrusionDetectionGNN(nn.Module):
    def __init__(self, num_features, num_classes, hidden_dim=64, heads=4, dropout=0.3):
        super(IntrusionDetectionGNN, self).__init__()

        self.dropout = dropout

        self.conv1 = GATConv(num_features, hidden_dim, heads=heads, dropout=dropout)
        self.bn1   = BatchNorm(hidden_dim * heads)

        self.conv2 = GATConv(hidden_dim * heads, hidden_dim, heads=heads, dropout=dropout)
        self.bn2   = BatchNorm(hidden_dim * heads)

        self.conv3 = GATConv(hidden_dim * heads, hidden_dim, heads=1, dropout=dropout)
        self.bn3   = BatchNorm(hidden_dim)

        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, num_classes)
        )

    def forward(self, data):
        x, edge_index, batch = data.x, data.edge_index, data.batch

        x = F.elu(self.bn1(self.conv1(x, edge_index)))
        x = F.dropout(x, p=self.dropout, training=self.training)

        x = F.elu(self.bn2(self.conv2(x, edge_index)))
        x = F.dropout(x, p=self.dropout, training=self.training)

        x = F.elu(self.bn3(self.conv3(x, edge_index)))

        x = global_mean_pool(x, batch)
        return self.classifier(x)


class NodeClassificationGNN(nn.Module):
    """
    Node-level classification GNN.
    Each individual network flow gets its own prediction.
    More useful for IDS because you want to know exactly
    which flows are malicious, not just whether a batch
    contains any attack.
    """

    def __init__(self, num_features, num_classes, hidden_dim=64, heads=4, dropout=0.3):
        super(NodeClassificationGNN, self).__init__()

        self.dropout = dropout

        self.conv1 = GATConv(num_features, hidden_dim, heads=heads, dropout=dropout)
        self.bn1   = BatchNorm(hidden_dim * heads)

        self.conv2 = GATConv(hidden_dim * heads, hidden_dim, heads=heads, dropout=dropout)
        self.bn2   = BatchNorm(hidden_dim * heads)

        self.conv3 = GATConv(hidden_dim * heads, hidden_dim, heads=1, dropout=dropout)
        self.bn3   = BatchNorm(hidden_dim)

        # No global pooling — one output per node
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, num_classes)
        )

    def forward(self, data):
        x, edge_index = data.x, data.edge_index

        x = F.elu(self.bn1(self.conv1(x, edge_index)))
        x = F.dropout(x, p=self.dropout, training=self.training)

        x = F.elu(self.bn2(self.conv2(x, edge_index)))
        x = F.dropout(x, p=self.dropout, training=self.training)

        x = F.elu(self.bn3(self.conv3(x, edge_index)))

        # Classify each node individually
        return self.classifier(x)


class EarlyStopping:
    """
    Stops training if validation loss stops improving.
    Prevents overfitting — memorizing training data
    instead of learning general patterns.
    """

    def __init__(self, patience=10, min_delta=0.001):
        self.patience    = patience
        self.min_delta   = min_delta
        self.counter     = 0
        self.best_loss   = None
        self.should_stop = False

    def __call__(self, val_loss):
        if self.best_loss is None:
            self.best_loss = val_loss
        elif val_loss < self.best_loss - self.min_delta:
            self.best_loss = val_loss
            self.counter   = 0
        else:
            self.counter += 1
            print(f"  Early stopping counter: {self.counter}/{self.patience}")
            if self.counter >= self.patience:
                self.should_stop = True

def get_class_weights(y_train, num_classes=15):
    """
    Calculate weights to handle imbalanced classes.
    Ensures all classes are covered even if some are
    missing from the sample.
    """
    classes = np.arange(num_classes)
    
    # Get classes actually present in y_train
    present_classes = np.unique(y_train)
    
    weights = compute_class_weight(
        class_weight='balanced',
        classes=present_classes,
        y=y_train
    )
    
    # Build full weight array — missing classes get weight 1.0
    full_weights = np.ones(num_classes)
    for i, cls in enumerate(present_classes):
        full_weights[cls] = weights[i]
    
    return torch.tensor(full_weights, dtype=torch.float)


if __name__ == "__main__":
    print("Testing model architecture...")

    model = NodeClassificationGNN(num_features=78, num_classes=15)
    print(model)

    total_params = sum(p.numel() for p in model.parameters())
    print(f"\nTotal parameters: {total_params:,}")
    print("\nModel test passed!")