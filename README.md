# FanaRAG 🤖📄

Local RAG (Retrieval-Augmented Generation) system built with SvelteKit and FastAPI. Runs entirely on-device using Ollama for LLM and embeddings.

## Capabilities

- **Local Execution:** All processing occurs on the host machine via Ollama.
- **Incremental Reasoning Stream:** Real-time streaming for reasoning models (Qwen, DeepSeek) including thought/reasoning blocks.
- **Interactive Citations:** Direct document mapping from inline citations (`[n]`) to a side-panel viewer.
- **Hybrid Retrieval:** Combined Vector search and BM25 text search via `sqlite-vec`.
- **Reactive Interface:** Auto-scrolling chat UI with manual scroll override.
- **Format Support:** PDF, DOCX, and TXT files.

## Technical Stack

- **Frontend:** Svelte 5 (SvelteKit), TailwindCSS, Marked, DOMPurify.
- **Backend:** FastAPI, Ollama SDK, SQLite-vec.
- **Default Models:**
    - LLM: `tripolskypetr/qwen3.5-uncensored-aggressive:4b`
    - Embedding: `qwen3-embedding:4b` (2560 dimensions)

## Setup

### Prerequisites
1. Install [Ollama](https://ollama.com).
2. Pull required models:
   ```bash
   ollama pull tripolskypetr/qwen3.5-uncensored-aggressive:4b
   ollama pull qwen3-embedding:4b
   ```

### Backend
1. Initialize environment:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
2. Execute runner:
   ```bash
   ./run.sh
   ```

### Frontend
1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```
2. Start development server:
   ```bash
   npm run dev
   ```

## Configuration

Modify `backend/config.py` to change models or dimensions:
```python
class Settings(BaseSettings):
    llm_model: str = "your-model"
    embedding_dim: int = 2560
```

## Maintenance

- **Pathing:** Uses absolute paths for data persistence in `backend/data/`.
- **Database Reset:** If dimensions change, clear `backend/data/db/` and re-upload documents.

## License

MIT
