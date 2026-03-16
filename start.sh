#!/usr/bin/env bash
# Start the Omise CX Triage Agent (backend + frontend)
# Usage: bash start.sh

set -e

export PYTHONUTF8=1
cd "$(dirname "$0")"

echo "==> Setting up DB and vector store..."
python -m db.seed
python -m vector_store.setup

echo "==> Starting FastAPI backend on :8001..."
PYTHONUTF8=1 python -m uvicorn backend.main:app --host 0.0.0.0 --port 8001 &
BACKEND_PID=$!
sleep 5

echo "==> Starting Streamlit dashboard..."
python -m streamlit run frontend/dashboard.py --server.port 8501

# Cleanup on exit
trap "kill $BACKEND_PID 2>/dev/null" EXIT
