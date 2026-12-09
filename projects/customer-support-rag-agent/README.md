# Customer Support RAG Agent

A practical Retrieval-Augmented Generation (RAG) API for answering customer-support questions from a private knowledge base. It extracts text from PDF and TXT files, chunks the content, creates OpenAI embeddings, retrieves the most relevant passages using cosine similarity, and generates an answer with source references.

## Architecture
1. Load PDF/TXT files from `knowledge_base/`.
2. Split text into overlapping chunks.
3. Embed chunks with `text-embedding-3-small`.
4. Embed the user's question and rank chunks by cosine similarity.
5. Generate an answer using only retrieved context and return source filenames.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add OPENAI_API_KEY to .env
uvicorn app:app --reload
```

Open http://127.0.0.1:8000/docs. Add your own policy PDFs or TXT files to `knowledge_base/`, then call `POST /ingest` and `POST /ask`.

## Main module
- `app.py` — ingestion, chunking, embedding, retrieval, grounded generation and FastAPI endpoints.

## Example request
```json
{"question":"How can a customer request a refund?"}
```

## Limitations
This starter uses in-memory storage, so re-ingest documents after restarting the server. It is a portfolio/demo project, not a production customer-data system. Add authentication, persistent vector storage, access controls and evaluation before production use.
