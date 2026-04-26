"""
ingest.py — Corpus ingestion pipeline for Reg Intelligence
Ingests EU AI Act, NIST AI RMF, and India DPDP Act PDFs into ChromaDB.
"""

import os
import re
import hashlib
import chromadb
import fitz  # PyMuPDF
from pathlib import Path
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

CORPUS_DIR = Path(__file__).parent.parent / "corpus"
CHROMA_DIR = Path(__file__).parent.parent / ".chroma"

CORPUS_METADATA = {
    "eu_ai_act.pdf": {
        "source": "EU AI Act",
        "jurisdiction": "European Union",
        "type": "regulation",
        "short": "EU AI Act",
    },
    "nist_ai_rmf.pdf": {
        "source": "NIST AI RMF",
        "jurisdiction": "United States",
        "type": "framework",
        "short": "NIST AI RMF",
    },
    "india_dpdp_act.pdf": {
        "source": "India DPDP Act 2023",
        "jurisdiction": "India",
        "type": "regulation",
        "short": "DPDP Act",
    },
}

CHUNK_SIZE = 500    # tokens approx (chars / 4)
CHUNK_OVERLAP = 80


def extract_text_from_pdf(pdf_path: Path) -> list[dict]:
    """Extract text page by page from a PDF, returning list of {page, text}."""
    doc = fitz.open(str(pdf_path))
    pages = []
    for i, page in enumerate(doc):
        text = page.get_text("text").strip()
        if text:
            pages.append({"page": i + 1, "text": text})
    doc.close()
    return pages


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into overlapping chunks by approximate token count (chars/4)."""
    words = text.split()
    chunks = []
    step = chunk_size - overlap
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + chunk_size])
        if len(chunk.strip()) > 60:  # skip trivially short chunks
            chunks.append(chunk.strip())
    return chunks


def detect_article_reference(text: str) -> str:
    """Try to extract an article or section reference from chunk text."""
    patterns = [
        r"Article\s+\d+[a-z]?",
        r"Annex\s+[IVX]+",
        r"Section\s+\d+",
        r"Chapter\s+[IVX\d]+",
        r"§\s*\d+",
        r"Recital\s+\d+",
        r"Govern\s+Function",
        r"MANAGE\s+Function",
        r"Section\s+\d+\(\d+\)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0)
    return ""


def ingest_corpus(force: bool = False) -> chromadb.Collection:
    """Ingest all corpus PDFs into ChromaDB. Skips if already ingested unless force=True."""
    embed_fn = SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    collection_name = "Reg_Intelligence_corpus"
    existing = [c.name for c in client.list_collections()]

    if collection_name in existing and not force:
        print(f"[ingest] Collection '{collection_name}' already exists. Skipping ingestion.")
        return client.get_collection(collection_name, embedding_function=embed_fn)

    if collection_name in existing:
        client.delete_collection(collection_name)

    collection = client.create_collection(
        name=collection_name,
        embedding_function=embed_fn,
        metadata={"hnsw:space": "cosine"},
    )

    pdf_files = list(CORPUS_DIR.glob("*.pdf"))
    if not pdf_files:
        print(f"[ingest] No PDFs found in {CORPUS_DIR}. Add corpus PDFs and re-run.")
        return collection

    total_chunks = 0
    for pdf_path in pdf_files:
        meta = CORPUS_METADATA.get(pdf_path.name, {
            "source": pdf_path.stem,
            "jurisdiction": "Unknown",
            "type": "document",
            "short": pdf_path.stem,
        })
        print(f"[ingest] Processing: {meta['source']} ...")

        pages = extract_text_from_pdf(pdf_path)
        ids, documents, metadatas = [], [], []

        for page_data in pages:
            chunks = chunk_text(page_data["text"])
            for chunk in chunks:
                chunk_id = hashlib.md5(chunk.encode()).hexdigest()[:16]
                article_ref = detect_article_reference(chunk)
                ids.append(chunk_id)
                documents.append(chunk)
                metadatas.append({
                    **meta,
                    "page": page_data["page"],
                    "article_ref": article_ref,
                })

        # Batch upsert
        batch_size = 100
        for i in range(0, len(ids), batch_size):
            collection.upsert(
                ids=ids[i : i + batch_size],
                documents=documents[i : i + batch_size],
                metadatas=metadatas[i : i + batch_size],
            )

        total_chunks += len(ids)
        print(f"[ingest]   → {len(ids)} chunks from {len(pages)} pages")

    print(f"[ingest] Done. Total chunks: {total_chunks}")
    return collection


def get_collection() -> chromadb.Collection:
    """Return the existing ChromaDB collection (must have been ingested first)."""
    embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_collection("privacyguard_corpus", embedding_function=embed_fn)


if __name__ == "__main__":
    ingest_corpus(force=False)
