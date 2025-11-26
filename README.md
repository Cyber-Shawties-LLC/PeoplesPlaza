# Penny – Multilingual Civic Chatbot (Backend)

This repository contains the FastAPI backend for **Penny**, a multilingual civic-focused AI assistant that can:
- Answer questions about local events and resources
- Provide basic weather information using Azure Maps
- Offer simple translation, sentiment, and bias checks

## Running Locally

1. Create and activate a virtual environment (recommended).
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the API with uvicorn from the project root:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
4. Open the interactive docs at `http://localhost:8000/docs`.

## Data & Models

- `data/` contains small JSON resources and sample inputs used by Penny.
- Heavy or local-only artifacts (e.g., `data/embeddings/`, any civic PDFs) are ignored via `.gitignore` so they are **not** pushed to GitHub.
- `models/` contains utility modules and configuration for Penny’s model helpers.

## Azure / Docker Notes

- The `Dockerfile` is set up to build a container image for deployment (including to Azure services).
- The `azure/` folder is reserved for Azure-specific deployment scripts and configuration; update those files as your Azure pipeline is finalized.

