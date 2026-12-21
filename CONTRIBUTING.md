# Contributing

Thanks for your interest in this GNN intrusion detection project.

## Setup

Follow the setup in [README.md](README.md). The dataset and trained
model are not in the repo; the API and tests run without them
(prediction endpoints return `503` until you train a model).

## Before opening a pull request

1. Run the lightweight tests (no GPU or dataset needed):
   ```bash
   pip install pytest httpx fastapi pandas
   python -m pytest tests/ -q
   ```
2. Lint the frontend if you touched it:
   ```bash
   cd frontend && npm install && npm run lint && npm run build
   ```
3. Keep changes focused; do not commit datasets, model weights,
   `alerts_db.json`, `.env` files, or virtual environments
   (they are git-ignored — please keep it that way).
4. If you change model architecture or preprocessing, note in the PR
   how it affects the reported metrics. Please report metrics from an
   actual evaluation run only — no estimated numbers.

## Reporting issues

Include your OS, Python/Node versions, the command you ran, and the
full error message. For prediction issues, say whether
`GET /health` reports `"model_ready": true`.
