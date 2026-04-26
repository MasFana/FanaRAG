#!/bin/bash

# Exit on error
set -e

# ROCm GFX override for Radeon 680M (gfx1035 -> gfx1030 compat)
export HSA_OVERRIDE_GFX_VERSION=10.3.0

echo "--- FanaRAG Backend Runner ---"

# Check if ollama is installed
if ! command -v ollama &> /dev/null; then
    echo "Error: ollama is not installed. Please install it from https://ollama.com"
    exit 1
fi

# Ensure ollama service is running
OLLAMA_PID=""
if ! ollama list &> /dev/null; then
    echo "Ollama service is not running. Starting it in background..."
    # HSA_OVERRIDE_GFX_VERSION is inherited by the child process via export above
    ollama serve > ollama.log 2>&1 &
    OLLAMA_PID=$!

    # Ensure background ollama is killed on script exit
    trap 'if [ -n "$OLLAMA_PID" ]; then echo "Stopping background Ollama (PID $OLLAMA_PID)..."; kill $OLLAMA_PID 2>/dev/null || true; fi' EXIT

    # Wait for it to be ready
    echo -n "Waiting for Ollama service to be ready..."
    for i in {1..20}; do
        if ollama list &> /dev/null; then
            echo "Ready!"
            break
        fi
        echo -n "."
        sleep 1
        if [ $i -eq 20 ]; then
            echo "Timeout: Ollama failed to start. Check ollama.log"
            exit 1
        fi
    done
fi

# Pull required models
echo "Checking/Pulling LLM model: tripolskypetr/qwen3.5-uncensored-aggressive:4b..."
ollama pull tripolskypetr/qwen3.5-uncensored-aggressive:4b

echo "Checking/Pulling Embedding model: qwen3-embedding:4b..."
ollama pull qwen3-embedding:4b

# Check for virtual environment
if [ ! -d "venv" ]; then
    echo "Error: venv directory not found. Create it with 'python -m venv venv && ./venv/bin/pip install -r requirements.txt'"
    exit 1
fi

# Start the backend
echo "Starting FastAPI server on http://localhost:8000..."
./venv/bin/uvicorn main:app --reload --host 0.0.0.0 --port 8000
