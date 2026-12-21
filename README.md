# Graph-based Intrusion Detection System (GNN-IDS)

![Python](https://img.shields.io/badge/Python-3.10--3.12-blue)
![PyTorch Geometric](https://img.shields.io/badge/PyTorch%20Geometric-GAT-orange)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688)
![React](https://img.shields.io/badge/React-Vite-61dafb)
![Dataset](https://img.shields.io/badge/Dataset-CIC--IDS--2017-lightgrey)
![Licence](https://img.shields.io/badge/Licence-MIT-green)

A network intrusion detection system that classifies network flows with a
**Graph Attention Network (GAT)** built in PyTorch Geometric, served through a
FastAPI backend with a React dashboard. Trained on the CIC-IDS-2017 dataset,
it distinguishes benign traffic from **14 attack types** (15 classes total),
including DDoS, PortScan, Bot, FTP-Patator and SSH-Patator.

> **Live browser demo:** https://dev-p-riya.github.io/ids.html
> Note: the browser demo is a lightweight heuristic simulation for
> illustration — it does **not** run the trained GNN. The real model runs
> locally via the FastAPI backend described below.

## Features

- Upload a network-flow CSV and get per-flow predictions with confidence
  and severity, plus an attack summary
- JSON API for programmatic / live-monitoring style prediction
- Dashboard with charts, alert history, and a network-graph visualisation
  (nodes coloured by predicted class)
- Alerts persisted to a local JSON store (capped at 1000) with
  summary-by-type/severity endpoints

## Architecture

```mermaid
flowchart LR
    CSV[CIC-IDS-2017 CSVs<br/>in data/] --> PRE[ml/preprocess.py<br/>clean, encode, scale]
    PRE --> GB[ml/graph_builder.py<br/>flows = nodes,<br/>shared dest. port = edges]
    GB --> TRAIN[ml/train.py<br/>3-layer GAT,<br/>class-weighted loss]
    TRAIN --> ART[(data/models/best_model.pt<br/>+ scaler/encoder pickles)]
    ART --> API[backend/ FastAPI<br/>/api/predict, /api/alerts]
    API --> UI[frontend/ React + Vite<br/>dashboard, upload,<br/>alerts, graph view]
```

- **Model** (`ml/model.py`): `NodeClassificationGNN` — three GAT layers
  (hidden dim 64, 4 attention heads, then 1 head) with batch norm, ELU and
  dropout 0.3, classifying each flow-node individually over 78 features.
  A graph-level variant (`IntrusionDetectionGNN`, global mean pooling) is
  also included.
- **Graph construction** (`ml/graph_builder.py`): training data is split
  into mini-graphs of 500 flows; flows sharing a destination port are
  connected, with sequential edges as a backbone.
- **Backend** (`backend/`): loads the model once at startup; if the
  artifacts are missing it still starts and `/health` reports
  `"model_ready": false` (prediction endpoints return `503`).
- **Frontend** (`frontend/`): React 19 + Vite, Recharts for charts,
  react-force-graph-2d for the graph view.

## Dataset

[CIC-IDS-2017](https://www.unb.ca/cic/datasets/ids-2017.html) — ~2.8 million
labelled network flows across benign traffic and 14 attack types. The dataset
and trained model are **not** in this repository (size); download the CSVs
(from the CIC site or Kaggle) into a `data/` folder at the repo root, then run
the training pipeline to produce the artifacts the backend needs:

```
data/
├── *.csv                  # downloaded CIC-IDS-2017 files
├── processed/             # scaler.pkl, label_encoder.pkl, feature_names.pkl, *.npy
├── graphs/                # train/val/test mini-graphs
└── models/best_model.pt   # trained weights
```

## Setup

Prerequisites: Python 3.10–3.12, Node.js 20+.

### 1. Python environment (Windows)

```powershell
git clone https://github.com/dev-p-riya/ids.git
cd ids
python -m venv venv
venv\Scripts\activate
# CPU-only PyTorch (skip if you want the default/CUDA wheel — see below):
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

### 1. Python environment (Linux/macOS)

```bash
git clone https://github.com/dev-p-riya/ids.git
cd ids
python3 -m venv venv
source venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

> **PyTorch / PyTorch Geometric variants:** the default PyPI `torch` wheel
> may pull a large CUDA build on Linux. CPU-only (above) is fine for
> inference and small training runs. For GPU training, install the CUDA
> wheel matching your driver from https://pytorch.org/get-started/locally/
> **before** `torch-geometric`, and keep their versions compatible
> (see the PyG installation docs). Split requirement files also exist:
> `backend/requirements.txt` and `ml/requirements.txt`.

### 2. Train the model (produces the artifacts in `data/`)

```bash
# Place CIC-IDS-2017 CSVs in data/ first.
cd ml
python preprocess.py      # clean, label-encode, scale, 80/10/10 split
python graph_builder.py   # build 500-node mini-graphs
python train.py           # train GAT, save data/models/best_model.pt
python evaluate.py        # optional: re-evaluate best model on test set
cd ..
```

### 3. Run backend + frontend

```bash
# Terminal 1 — backend (from repo root, venv active)
cd backend
uvicorn main:app --host 127.0.0.1 --port 8000
# add --reload for local development only

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. On Windows, `start.bat` launches both
(it expects `backend/venv` to exist). API docs: http://localhost:8000/docs.

Configuration is via environment variables — see [`.env.example`](.env.example)
(backend: `CORS_ORIGINS`, `IDS_DATA_DIR`, `IDS_ALERTS_DB`) and
`frontend/.env.example` (`VITE_API_URL`).

## API usage

```bash
# Health (model_ready=false until artifacts exist)
curl http://localhost:8000/health

# Classify a CSV of network flows (max 10 MB, first 1000 rows used)
curl -X POST -F "file=@flows.csv" http://localhost:8000/api/predict/csv

# Classify raw JSON flows
curl -X POST http://localhost:8000/api/predict/flows \
  -H "Content-Type: application/json" \
  -d '[{"Destination Port": 80, "Flow Duration": 1000}]'

# Alerts
curl http://localhost:8000/api/alerts
curl http://localhost:8000/api/alerts/summary
curl -X DELETE http://localhost:8000/api/alerts
```

Example prediction response (abbreviated):

```json
{
  "status": "success",
  "total_flows": 2,
  "attacks_found": 1,
  "predictions": [
    {"flow_index": 0, "prediction": "BENIGN", "confidence": 0.93,
     "is_attack": false, "severity": "none"},
    {"flow_index": 1, "prediction": "PortScan", "confidence": 0.88,
     "is_attack": true, "severity": "low"}
  ]
}
```

## Model performance

As reported from the original training run (test split):

- **Test accuracy: 65.2%**
- SSH-Patator recall: 99% · FTP-Patator recall: 97% · PortScan recall: 93%

These are the author's recorded figures; the dataset and weights are not in
the repo, so they cannot be re-verified from a fresh clone without
retraining. Treat 65.2% honestly: the model catches some attack types very
well and others poorly (see Limitations).

## Tests

Lightweight tests mock the GNN — no GPU, dataset, or trained model needed:

```bash
pip install pytest httpx fastapi pandas
python -m pytest tests/ -q
```

They cover feature cleaning (column alignment, inf/NaN handling), severity
mapping, health/alerts endpoints, mocked prediction, and input validation
(empty flows, non-CSV upload, missing-model `503`).

## Project structure

```
ids/
├── backend/            FastAPI API (main.py, routes/, services/inference.py)
├── frontend/           React + Vite dashboard (src/pages, src/components)
├── ml/                 preprocess.py, graph_builder.py, model.py,
│                       train.py, evaluate.py, explore_data.py
├── tests/              pytest suite (mocked model)
├── requirements.txt    full Python deps (backend/ and ml/ have subsets)
├── start.bat           Windows launcher (backend + frontend)
└── data/               dataset + artifacts — local only, git-ignored
```

## Limitations

- **65.2% test accuracy** overall. CIC-IDS-2017 is heavily imbalanced
  (mostly benign); class-weighted loss helps, but rare classes
  (e.g. Heartbleed, Infiltration) remain hard, and per-class performance
  varies a lot. This is a learning/portfolio project, not a production IDS.
- **Preprocessing leakage:** the scaler is fit on the full dataset before
  the train/val/test split (`ml/preprocess.py`), which can make reported
  metrics slightly optimistic.
- **Inference graph ≠ training graph:** training connects flows sharing a
  destination port; the API currently connects flows sequentially
  (`backend/services/inference.py`), so served predictions don't perfectly
  match training conditions.
- Graph building is O(n²) within each mini-graph and training uses a
  200k-flow sample, not the full 2.8M.
- Only the first 1000 flows / 10 MB per upload are classified.
- Alerts are stored in a JSON file (demo scale, not concurrency-safe);
  there is no authentication — run locally or behind your own auth/reverse
  proxy. Only load pickle/model artifacts you produced or fully trust.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE)
