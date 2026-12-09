"""Customer Support RAG Agent: PDF/TXT ingestion, embedding retrieval and grounded answers."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import OpenAI
from pydantic import BaseModel, Field
from pypdf import PdfReader

load_dotenv()
BASE_DIR = Path(__file__).parent
KB_DIR = BASE_DIR / "knowledge_base"
KB_DIR.mkdir(exist_ok=True)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
EMBED_MODEL = "text-embedding-3-small"
chunks: list[dict[str, Any]] = []
vectors: np.ndarray | None = None

app = FastAPI(title="Customer Support RAG Agent", version="1.0.0")


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=10)


def read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    return ""


def split_text(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    clean = " ".join(text.split())
    if not clean:
        return []
    step = size - overlap
    return [clean[i:i + size] for i in range(0, len(clean), step)]


def embed_texts(texts: list[str]) -> np.ndarray:
    response = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return np.asarray([item.embedding for item in response.data], dtype=np.float32)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "customer-support-rag-agent"}


@app.post("/ingest")
def ingest() -> dict[str, int]:
    global chunks, vectors
    documents = []
    for path in sorted(KB_DIR.iterdir()):
        text = read_document(path)
        for index, part in enumerate(split_text(text)):
            documents.append({"text": part, "source": path.name, "chunk": index})
    if not documents:
        raise HTTPException(400, "No readable PDF/TXT documents found in knowledge_base/.")
    try:
        new_vectors = embed_texts([item["text"] for item in documents])
    except Exception as exc:
        raise HTTPException(502, f"Embedding request failed: {exc}") from exc
    chunks, vectors = documents, new_vectors
    return {"documents": len({item["source"] for item in chunks}), "chunks": len(chunks)}


@app.post("/ask")
def ask(request: AskRequest) -> dict[str, Any]:
    if not chunks or vectors is None:
        raise HTTPException(409, "Knowledge base is empty. Add files and call POST /ingest first.")
    try:
        query_vector = embed_texts([request.question])[0]
        scores = vectors @ query_vector / (
            np.linalg.norm(vectors, axis=1) * np.linalg.norm(query_vector) + 1e-10
        )
        best = np.argsort(scores)[::-1][:request.top_k]
        selected = [chunks[int(i)] for i in best]
        context = "\n\n".join(
            f"[Source: {item['source']} | Chunk: {item['chunk']}]\n{item['text']}"
            for item in selected
        )
        completion = client.chat.completions.create(
            model=CHAT_MODEL,
            temperature=0.1,
            messages=[
                {"role": "system", "content": (
                    "You are a careful customer-support knowledge assistant. "
                    "Answer only from the supplied context. If the context does not "
                    "contain the answer, say you do not have enough information. "
                    "Do not invent policies, prices, or commitments. Cite source filenames."
                )},
                {"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION:\n{request.question}"},
            ],
        )
        answer = completion.choices[0].message.content or ""
        return {
            "answer": answer,
            "sources": list(dict.fromkeys(item["source"] for item in selected)),
            "retrieval_scores": [round(float(scores[int(i)]), 4) for i in best],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"RAG request failed: {exc}") from exc
