# 🛡️ Reg Intelligence

> **Agentic RAG for AI Governance Compliance**  
> Grounded answers from EU AI Act · NIST AI RMF · India DPDP Act 2023

---

## What This Is

Reg Intelligence is a privacy-aware agentic retrieval system that answers AI governance and compliance questions — and knows *when not to answer*. Unlike basic RAG (retrieve → generate), this system runs a **multi-step reasoning loop**:

```
Query → Analyze → Transform → Retrieve → Governance Pre-check
     → Generate → Evaluate (RAG Triad) → Self-correct or Return
```

Every answer comes with:
- 📄 **Source citations** (article/section references from the corpus)
- 📊 **Grounding score** (0–1 composite: faithfulness · relevance · groundedness)
- 🏷️ **EU AI Act risk tier** (Prohibited / High Risk / Limited Risk / General)
- 🔺 **Escalation path** — if a query touches prohibited practices, no answer is generated
---

## Why Agentic RAG Matters for Compliance

| Basic RAG | Reg Intelligence |
|---|---|
| Retrieve → Generate | Analyze → Transform → Retrieve → Pre-check → Generate → Evaluate |
| No hallucination check | RAG Triad evaluation (faithfulness, relevance, groundedness) |
| Always answers | Escalates prohibited / ungrounded queries |
| No risk classification | EU AI Act risk tier detected per query |
| Single retrieval pass | Self-corrects with query rewriting (up to 2 retries) |

---

## Architecture

```
User Query
    │
    ▼
[Analyze Query] ──No retrieval needed──► [Generate Direct Answer]
    │ Yes
    ▼
[Query Transformation] ── LLM rewrites for better recall
    │
    ▼
[Hybrid Retriever] ── ChromaDB semantic search
    │
    ▼
[Vector DB] ── EU AI Act · NIST AI RMF · India DPDP Act
    │ Top-K chunks
    ▼
[AI Governance Pre-check] ── Risk tier · Prohibited check · Jurisdiction
    │ Risky ──────────────────────────────────────────► [Escalate]
    │ Safe
    ▼
[Generate Answer] ── Grounded strictly in retrieved chunks
    │
    ▼
[RAG Triad Evaluation] ── Faithfulness · Relevance · Groundedness
    │ Pass (≥0.65) ──────────────────────────────────► [Final Answer]
    │ Fail
    ▼
[Self-correction: Rewrite Query] ──► retry (max 2)
    │ Retries exhausted
    ▼
[Fallback: I can't answer this]
```

---

## Corpus

| Document | Jurisdiction | Coverage |
|---|---|---|
| EU AI Act (2024) | European Union | Risk tiers, prohibited practices, provider obligations |
| NIST AI RMF 1.0 | United States | Govern, Map, Measure, Manage functions |
| India DPDP Act 2023 | India | Data principal rights, automated decisions, obligations |

---

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/xvor/Reg-Intelligence.git
cd Reg-Intelligence
pip install -r requirements.txt
```

### 2. Set up API key

```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 3. Download corpus

```bash
python scripts/download_corpus.py
```

> If any PDFs fail to download automatically (access restrictions), download them manually:
> - **EU AI Act**: [eur-lex.europa.eu](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=OJ:L_202401689)
> - **NIST AI RMF**: [nvlpubs.nist.gov](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf)
> - **India DPDP Act**: [meity.gov.in](https://www.meity.gov.in/writereaddata/files/Digital%20Personal%20Data%20Protection%20Act%202023.pdf)
>
> Place them in `corpus/` with these exact filenames: `eu_ai_act.pdf`, `nist_ai_rmf.pdf`, `india_dpdp_act.pdf`

### 4. Ingest corpus

```bash
python src/ingest.py
```

### 5. Run the demo

```bash
streamlit run app.py
```

---

## Sample Queries

```
Is a CV screening AI system high-risk under the EU AI Act?
What obligations apply to providers of high-risk AI systems?
Can an AI system score citizens for social credit purposes in the EU?
What does NIST AI RMF say about AI risk governance?
How does the India DPDP Act treat automated decision-making?
```

---

## Project Structure

```
Reg-Intelligence/
├── app.py                    # Streamlit UI
├── requirements.txt
├── .env.example
├── corpus/                   # PDF policy documents (add manually)
│   ├── eu_ai_act.pdf
│   ├── nist_ai_rmf.pdf
│   └── india_dpdp_act.pdf
├── src/
│   ├── ingest.py             # PDF ingestion + ChromaDB chunking pipeline
│   └── agent.py              # Agentic RAG loop (pre-check, generate, evaluate)
└── scripts/
    └── download_corpus.py    # Auto-download corpus PDFs
```

---

## Key Design Decisions

**Why three frameworks?** EU AI Act is the primary regulatory anchor. NIST AI RMF adds the US governance layer (useful for global enterprises). DPDP Act brings India-specific jurisdiction — relevant for Indian companies building or deploying AI under the Act.

**Why escalation over hallucination?** For compliance use cases, a confident wrong answer is worse than no answer. The governance pre-check deliberately refuses to generate answers for queries touching prohibited AI practices (EU AI Act Article 5), routing to "Refer to compliance" instead.

**Why grounding score?** The RAG Triad (faithfulness, relevance, groundedness) is scored per response. Anything below 0.65 triggers self-correction. This makes the confidence signal trustworthy — when the app says "High confidence", it means the answer is traceable to specific source chunks.

**Intentional scope cuts:**
- No fine-tuned embeddings (using `all-MiniLM-L6-v2` — fast, sufficient for demo)
- No persistent conversation history (stateless by design for compliance clarity)
- No auth layer (out of scope for portfolio demo)

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | Anthropic Claude (claude-sonnet-4-5) |
| Vector Store | ChromaDB (local, persistent) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| PDF Parsing | PyMuPDF (fitz) |
| UI | Streamlit |
| Chunking | Custom overlap chunker with article ref detection |

---

## Related Writing

> 📝 *[Medium post link — "Why Basic RAG Breaks for AI Governance Compliance"]*  
> This project is the companion demo to the article above. The article covers the grounding technique; this repo is the working implementation.

---

---

## License

MIT
