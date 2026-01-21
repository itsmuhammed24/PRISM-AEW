# PRISM-AEW

PRISM-AEW is an early warning system that turns multilingual media into risk signals and explainable alerts.  Articles are ingested from external sources (e.g., GDELT), scored, and stored in Postgres with pgvector embeddings. The demo dashboard lets you explore trends, alerts, and semantic similarity directly from the data layer.

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

- API health: `http://localhost:8000/health`
- Dashboard: `http://localhost:8501`

## Demo flow

1. **Overview** → top high‑risk articles
2. **Trends** → daily risk evolution
3. **Alerts** → anomalies (can be empty)
4. **Alert detail** → explanation + drivers
5. **Semantic search** → similar articles via pgvector

## Features

- Ingestion → scoring → early warning (z‑score)
- Explainable alerts (top driver articles)
- pgvector similarity search
- Streamlit dashboard

## Local dev (optional)

```bash
pip install -r requirements.txt
make api
make streamlit
```
