#2
import numpy as np
import torch
from torch_geometric.data import Data, DataLoader
import pickle
import os

def load_processed_data():
    print("Loading preprocessed data...")
    
    X_train = np.load("../data/processed/X_train.npy")
    X_val   = np.load("../data/processed/X_val.npy")
    X_test  = np.load("../data/processed/X_test.npy")
    y_train = np.load("../data/processed/y_train.npy")
    y_val   = np.load("../data/processed/y_val.npy")
    y_test  = np.load("../data/processed/y_test.npy")
    
    print(f"Train: {X_train.shape}, Val: {X_val.shape}, Test: {X_test.shape}")
    return X_train, X_val, X_test, y_train, y_val, y_test

def build_graph(X, y, batch_size=1000):
    """
    Convert network flows into a graph.
    
    Each flow becomes a NODE in the graph.
    We connect nodes (flows) that are similar to each other
    by looking at their destination port — flows going to
    the same port are likely related and should be connected.
    
    This is the key idea of GNN for IDS:
    instead of classifying each flow in isolation,
    we look at how flows relate to each other.
    An attack often involves many flows to the same port.
    """
    print(f"Building graph from {len(X)} flows...")
    
    # Convert to tensors (the format PyTorch understands)
    x_tensor = torch.tensor(X, dtype=torch.float)
    y_tensor = torch.tensor(y, dtype=torch.long)
    
    # Build edges — connect flows that share destination port
    # Port is the first feature (index 0) in our dataset
    # We work in batches to avoid running out of memory
    
    edge_sources = []
    edge_targets = []
    
    total = len(X)
    for start in range(0, total, batch_size):
        end = min(start + batch_size, total)
        batch = X[start:end, 0]  # destination port column
        
        # Within this batch, connect flows with same destination port
        for i in range(len(batch)):
            for j in range(i + 1, len(batch)):
                if batch[i] == batch[j]:
                    actual_i = start + i
                    actual_j = start + j
                    edge_sources.append(actual_i)
                    edge_targets.append(actual_j)
                    # Add reverse edge too (undirected graph)
                    edge_sources.append(actual_j)
                    edge_targets.append(actual_i)
        
        if start % 10000 == 0:
            print(f"  Processed {start}/{total} flows...")
    
    if len(edge_sources) == 0:
        # Fallback: if no shared ports found, connect each node to next
        print("  No shared ports found, using sequential edges...")
        for i in range(len(X) - 1):
            edge_sources.append(i)
            edge_targets.append(i + 1)
            edge_sources.append(i + 1)
            edge_targets.append(i)
    
    edge_index = torch.tensor(
        [edge_sources, edge_targets], 
        dtype=torch.long
    )
    
    print(f"Graph built: {len(X)} nodes, {len(edge_sources)} edges")
    
    return Data(x=x_tensor, edge_index=edge_index, y=y_tensor)

def build_mini_graphs(X, y, graph_size=500):
    """
    For training we split data into many small graphs
    instead of one huge graph.
    
    Why? One graph with 2 million nodes would need
    hundreds of GB of RAM. Small graphs of 500 nodes
    each are manageable and train faster.
    
    Each mini-graph is a snapshot of network traffic
    during a short time window.
    """
    print(f"Building mini-graphs of size {graph_size}...")
    
    graphs = []
    total = len(X)
    
    for start in range(0, total, graph_size):
        end = min(start + graph_size, total)
        
        X_chunk = X[start:end]
        y_chunk = y[start:end]
        
        x_tensor = torch.tensor(X_chunk, dtype=torch.float)
        y_tensor = torch.tensor(y_chunk, dtype=torch.long)
        
        # Build edges within this mini-graph
        # Connect flows with same destination port
        ports = X_chunk[:, 0]
        edge_sources = []
        edge_targets = []
        
        for i in range(len(ports)):
            for j in range(i + 1, len(ports)):
                if ports[i] == ports[j]:
                    edge_sources.append(i)
                    edge_targets.append(j)
                    edge_sources.append(j)
                    edge_targets.append(i)
        
        # Always add sequential edges as backbone
        for i in range(len(X_chunk) - 1):
            edge_sources.append(i)
            edge_targets.append(i + 1)
            edge_sources.append(i + 1)
            edge_targets.append(i)
        
        edge_index = torch.tensor(
            [edge_sources, edge_targets],
            dtype=torch.long
        )
        
        graph = Data(x=x_tensor, edge_index=edge_index, y=y_tensor)
        graphs.append(graph)
        
        if len(graphs) % 100 == 0:
            print(f"  Built {len(graphs)} graphs...")
    
    print(f"Total mini-graphs: {len(graphs)}")
    return graphs

def save_graphs(train_graphs, val_graphs, test_graphs):
    print("\nSaving graphs...")
    os.makedirs("../data/graphs", exist_ok=True)
    
    torch.save(train_graphs, "../data/graphs/train_graphs.pt")
    torch.save(val_graphs,   "../data/graphs/val_graphs.pt")
    torch.save(test_graphs,  "../data/graphs/test_graphs.pt")
    
    print(f"Saved {len(train_graphs)} train, {len(val_graphs)} val, {len(test_graphs)} test graphs")

if __name__ == "__main__":
    X_train, X_val, X_test, y_train, y_val, y_test = load_processed_data()

    # Increased sample size for better coverage of all attack types
    SAMPLE     = 200000
    VAL_SAMPLE = 40000
    TEST_SAMPLE= 40000

    print(f"\nUsing {SAMPLE} samples for graph building")

    X_train_s = X_train[:SAMPLE]
    y_train_s = y_train[:SAMPLE]
    X_val_s   = X_val[:VAL_SAMPLE]
    y_val_s   = y_val[:VAL_SAMPLE]
    X_test_s  = X_test[:TEST_SAMPLE]
    y_test_s  = y_test[:TEST_SAMPLE]

    train_graphs = build_mini_graphs(X_train_s, y_train_s, graph_size=500)
    val_graphs   = build_mini_graphs(X_val_s,   y_val_s,   graph_size=500)
    test_graphs  = build_mini_graphs(X_test_s,  y_test_s,  graph_size=500)

    save_graphs(train_graphs, val_graphs, test_graphs)
    print("\nGraph building complete!")