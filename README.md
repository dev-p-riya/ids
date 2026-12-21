# Graph-based Intrusion Detection System (GNN-IDS)

A real-time network intrusion detection system using Graph Neural Networks (GNN) built with PyTorch Geometric, FastAPI, and React.

## What it does

- Analyses network traffic CSV files and detects attacks using a trained GNN model
- Classifies 14 types of network attacks including DDoS, PortScan, Bot, FTP-Patator, SSH-Patator and more
- Displays results on an interactive dashboard with charts and alert history
- Visualises the network graph with animated nodes colored by attack type

## Tech stack

| Layer | Technology |
|-------|-----------|
| ML Model | PyTorch + PyTorch Geometric (Graph Attention Network) |
| Backend | FastAPI + Python |
| Frontend | React + Vite |
| Dataset | CIC-IDS-2017 (2.8 million network flows) |

## Project structure
ids-project/
├── backend/         FastAPI REST API server
│   ├── main.py
│   ├── routes/
│   └── services/
├── frontend/        React web application
│   └── src/
│       ├── pages/
│       └── components/
├── ml/              GNN model code
│   ├── preprocess.py
│   ├── graph_builder.py
│   ├── model.py
│   └── train.py
└── start.bat        One-click launcher

## How to run locally

### Requirements
- Python 3.12
- Node.js 20+

### Setup

1. Clone the repository
```bash
git clone https://github.com/yourusername/ids-project.git
cd ids-project
```

2. Set up backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install fastapi uvicorn python-multipart torch torch-geometric numpy scikit-learn pandas
```

3. Set up ML environment
```bash
cd ../ml
python -m venv venv
venv\Scripts\activate
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install torch-geometric pandas numpy scikit-learn matplotlib seaborn
```

4. Set up frontend
```bash
cd ../frontend
npm install
```

5. Download the CIC-IDS-2017 dataset from Kaggle and place CSV files in the `data/` folder

6. Run preprocessing and training
```bash
cd ml
venv\Scripts\activate
python preprocess.py
python graph_builder.py
python train.py
```

7. Start the system
```bash
# Double-click start.bat
# OR run manually:
# Terminal 1: cd backend && venv\Scripts\activate && uvicorn main:app --reload
# Terminal 2: cd frontend && npm run dev
```

8. Open http://localhost:5173

## Model performance

- Test accuracy: 65.2%
- SSH-Patator recall: 99%
- FTP-Patator recall: 97%
- PortScan recall: 93%

## Author

Made as a college project demonstrating GNN-based intrusion detection.