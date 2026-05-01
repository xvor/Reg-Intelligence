# Product Requirements Document
## Reg Intelligence — Agentic RAG for AI Regulatory Compliance
 
| Field | Detail |
|---|---|
| **Product Name** | Reg Intelligence |
| **Version** | 1.0 |
| **Author** | Vijay ([@xvor](https://github.com/xvor)) |
| **Status** | Shipped — Open Source |
| **Last Updated** | May 2026 |
| **GitHub** | [github.com/xvor/reg-intelligence](https://github.com/xvor/reg-intelligence) |
 
---
 
## 1. Overview
 
### 1.1 Problem Statement
 
Compliance and governance teams increasingly rely on AI-assisted Q&A to navigate complex regulatory frameworks — EU AI Act, NIST AI RMF, India DPDP Act. Standard RAG systems retrieve and generate answers without any mechanism to:
 
- Determine whether the retrieved context is *sufficient* to answer confidently
- Detect whether a query touches a *prohibited or high-risk* practice
- Signal *confidence* so users know when to trust the answer vs escalate to a human
In high-stakes domains, a confidently wrong answer is worse than no answer. This is the core gap Reg Intelligence addresses.
 
### 1.2 Solution
 
Reg Intelligence is an **agentic RAG system** that adds a four-layer governance pattern on top of standard retrieval:
 
1. **Query transformation** — LLM rewrites queries for better corpus recall
2. **Governance pre-check** — classifies risk tier and detects prohibited practices before generation
3. **Grounded generation** — answer strictly constrained to retrieved source chunks
4. **RAG Triad evaluation** — scores every answer on faithfulness, relevance, and groundedness; self-corrects before returning
### 1.3 Target Users
 
| User | Need |
|---|---|
| Compliance officers | Quick, cited answers to regulatory questions without reading entire Acts |
| AI governance teams | Risk classification of AI use cases against EU AI Act Annex III |
| Legal and policy teams | Cross-jurisdictional regulatory lookups (EU + India + US) |
| Developers / PMs | Reference implementation of agentic RAG for high-stakes domains |
 
---
 
## 2. Goals and Non-Goals
 
### 2.1 Goals
 
- Provide grounded, cited answers to AI governance and compliance questions
- Classify queries by EU AI Act risk tier (Prohibited / High Risk / Limited Risk / General)
- Escalate queries touching prohibited AI practices instead of generating guidance
- Return a grounding score (0–1) with every answer so users can calibrate trust
- Self-correct through query rewriting when initial retrieval is insufficient
- Serve as a reference implementation of the agentic RAG governance pattern
### 2.2 Non-Goals
 
- This is not a legal advice tool — it does not replace qualified legal counsel
- Does not support real-time regulatory updates (corpus is static; requires manual re-ingestion)
- Does not support multi-turn conversation history (stateless by design)
- Does not include user authentication or RBAC (v1 scope)
- Does not cover all global AI regulations — scoped to EU AI Act, NIST AI RMF, India DPDP Act
---
 
## 3. User Stories
 
### 3.1 Core Query Flow
 
> **As a** compliance officer,  
> **I want to** ask plain-English questions about the EU AI Act,  
> **So that** I can get a cited, grounded answer without reading the entire regulation.
 
**Acceptance criteria:**
- Answer cites specific article/section from the corpus
- Answer includes the EU AI Act risk tier for the query topic
- Grounding score is displayed alongside the answer
- Response time under 15 seconds
---
 
> **As a** governance team member,  
> **I want to** know if a proposed AI use case is prohibited under the EU AI Act,  
> **So that** I can flag it before the team invests further.
 
**Acceptance criteria:**
- Query touching Article 5 prohibited practices triggers escalation card
- No generated answer is returned for prohibited practice queries
- Escalation card clearly states "Refer to compliance / legal"
---
 
> **As a** developer evaluating the pattern,  
> **I want to** see the agent's reasoning trace,  
> **So that** I can understand how retrieval, pre-check, and evaluation work together.
 
**Acceptance criteria:**
- Reasoning trace is accessible via an expandable panel in the UI
- Trace shows each step: query analysis → transformation → retrieval → pre-check → generation → evaluation
- Retry attempts and rewritten queries are visible in the trace
---
 
> **As a** user who asks an out-of-scope question,  
> **I want** the system to tell me it can't answer rather than hallucinate,  
> **So that** I don't act on incorrect regulatory guidance.
 
**Acceptance criteria:**
- Queries with grounding score below threshold after max retries return a fallback message
- Fallback message does not fabricate regulatory content
- Fallback message directs user to primary source documents
---
 
## 4. Functional Requirements
 
### 4.1 Corpus Ingestion Pipeline
 
| Requirement | Detail |
|---|---|
| Supported formats | PDF |
| Corpus documents | EU AI Act, NIST AI RMF 1.0, India DPDP Act 2023 |
| Chunking strategy | Overlap chunking (500 tokens, 80 token overlap) |
| Metadata per chunk | Source document, jurisdiction, article reference, page number |
| Vector store | ChromaDB (local, persistent) |
| Embedding model | `all-MiniLM-L6-v2` (sentence-transformers) |
| Re-ingestion | Supported via force flag; deletes and rebuilds collection |
 
### 4.2 Agentic RAG Loop
 
| Step | Requirement |
|---|---|
| Query analysis | LLM determines if retrieval is needed; routes accordingly |
| Query transformation | LLM rewrites query with domain-specific terminology for better recall |
| Retrieval | Semantic search via ChromaDB; returns top-6 chunks by cosine similarity |
| Governance pre-check | Keyword + LLM-based risk classification before generation |
| Risk tier detection | Prohibited / High Risk / Limited Risk / General / Unclassified |
| Jurisdiction detection | EU / India / US / General |
| Generation | Claude claude-sonnet-4-5; strictly constrained to retrieved chunks |
| RAG Triad evaluation | Faithfulness (0.4) + Relevance (0.3) + Groundedness (0.3) = composite score |
| Pass threshold | ≥ 0.65 composite score |
| Self-correction | Query rewrite + re-retrieval on fail; max 2 retries |
| Fallback | Explicit "cannot answer" message after max retries |
| Escalation | Immediate on prohibited practice detection; no answer generated |
 
### 4.3 User Interface
 
| Element | Requirement |
|---|---|
| Query input | Free-text, multi-line |
| Sample queries | Pre-loaded in sidebar for immediate demo |
| Answer display | Markdown rendered, with citations |
| Citation cards | Source · Article ref · Page · Similarity score |
| Risk tier badge | Colour-coded: Prohibited (red) / High Risk (amber) / Limited (blue) / General (grey) |
| Confidence badge | High (green) / Medium (amber) / Low (red) / Escalate (purple) |
| Grounding score | Visual progress bar + numeric score |
| Jurisdiction display | Detected jurisdictions shown per answer |
| Reasoning trace | Expandable panel showing all agent steps |
| Escalation card | Distinct purple card; no answer text shown |
| Corpus status | Sidebar indicator showing PDF count and ingest status |
| Re-ingest button | Available in sidebar for corpus refresh |
 
---
 
## 5. Non-Functional Requirements
 
| Requirement | Target |
|---|---|
| Response time | < 15 seconds per query (including retrieval + 3–5 LLM calls) |
| Corpus size | Supports up to 5 PDF documents in v1 |
| Retry limit | Maximum 2 self-correction retries per query |
| LLM | Anthropic Claude (claude-sonnet-4-5) |
| Local operation | Fully local except LLM API calls — no data sent to third-party vector services |
| Reproducibility | Open corpus (public regulatory documents); reproducible by anyone with an Anthropic API key |
 
---
 
## 6. Architecture
 
```
User Query
    │
    ▼
[Query Analyzer] ── needs retrieval? ──No──► [Direct Generation]
    │ Yes                                            │
    ▼                                                │
[Query Transformer] ── LLM rewrites query            │
    │                                                │
    ▼                                                │
[Hybrid Retriever] ── ChromaDB semantic search       │
    │                                                │
    ▼                                                │
[Governance Pre-check] ── risk tier · prohibited?    │
    │ Risky ──► [Escalation Card]                    │
    │ Safe                                           │
    ▼                                                │
[LLM Generator] ── grounded in chunks only ◄─────────┘
    │
    ▼
[RAG Triad Evaluator] ── faithfulness · relevance · groundedness
    │ Pass ──► [Final Answer + Citations + Score]
    │ Fail
    ▼
[Query Rewriter] ── retry (max 2)
    │ Exhausted
    ▼
[Fallback Response]
```
 
### 6.1 Tech Stack
 
| Layer | Technology | Rationale |
|---|---|---|
| LLM | Anthropic Claude (claude-sonnet-4-5) | Strong instruction following; grounding-friendly |
| Vector store | ChromaDB | Local, persistent, no external service dependency |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | Fast, sufficient for semantic search over regulatory text |
| PDF parsing | PyMuPDF (fitz) | Reliable text extraction; handles dense regulatory PDFs |
| UI | Streamlit | Fast to build; demo-friendly; no frontend overhead |
| Orchestration | Custom Python agent loop | Full control over step sequencing and retry logic |
 
---
 
## 7. Intentional Scope Decisions
 
These are deliberate product choices, not gaps.
 
| Decision | Rationale |
|---|---|
| No fine-tuned embeddings | General-purpose embeddings sufficient for public regulatory corpus; keeps setup reproducible |
| Stateless (no conversation history) | Compliance answers should stand independently; prior context should not influence regulatory guidance |
| No authentication / RBAC | Out of scope for v1 open-source demo; first addition for any production deployment |
| Keyword-based risk tier detection | Fast, transparent, debuggable; LLM classification used only for answer evaluation |
| Max 2 retries | Balances answer quality with response time and API cost |
| Corpus limited to 3 documents | Scoped to demonstrable, reproducible setup; corpus expansion is v2 |
 
---
 
## 8. Risks and Mitigations
 
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Retrieved chunks miss the relevant article | Medium | High | Overlap chunking + article ref metadata + query transformation |
| Grounding score miscalibrated | Medium | Medium | Triad is a proxy; users shown score to calibrate trust themselves |
| Prohibited practice detection misses a query | Low | High | Keyword list + LLM pre-check; escalation bias (prefer to escalate over answer) |
| PDF download URLs become unavailable | Medium | Low | Manual download instructions provided; corpus is public |
| LLM API latency spikes | Low | Medium | No hard timeout in v1; acceptable for demo use case |
 
---
 
## 9. Future Roadmap
 
### v1.1 — Retrieval Quality
- Fine-tuned legal embedding model (e.g. `legal-bert`) for better regulatory text retrieval
- Re-ranking layer (cross-encoder) on top of initial retrieval
### v1.2 — Corpus Expansion
- UK AI Safety Institute framework
- Canada Artificial Intelligence and Data Act (AIDA)
- Singapore Model AI Governance Framework
### v2.0 — Multi-hop Reasoning
- Graph RAG for cross-jurisdictional queries (e.g. EU AI Act + DPDP Act simultaneously)
- Citation graph showing how multiple articles relate to a single answer
### v2.1 — Production Readiness
- RBAC on corpus documents
- Conversation history with citation carry-forward
- Confidence calibration against human-annotated regulatory Q&A dataset
- API endpoint (FastAPI) for integration with enterprise tools
---
 
## 10. Success Metrics
 
For a production deployment, the following metrics would define success:
 
| Metric | Definition | Target |
|---|---|---|
| Grounding rate | % of answers with score ≥ 0.65 on first retrieval pass | > 75% |
| Escalation precision | % of escalations that a compliance expert would also escalate | > 90% |
| Fallback rate | % of queries that exhaust retries and return fallback | < 10% |
| User trust score | Self-reported confidence in answers (post-query survey) | > 4/5 |
| Query response time | End-to-end latency per query | < 15s |
 
---
 
## 11. References
 
- [EU AI Act (2024)](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=OJ:L_202401689)
- [NIST AI Risk Management Framework 1.0](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf)
- [India Digital Personal Data Protection Act 2023](https://www.meity.gov.in/writereaddata/files/Digital%20Personal%20Data%20Protection%20Act%202023.pdf)
- [Medium Post — Grounded by Design](https://medium.com/@xvor)
- [GitHub Repository](https://github.com/xvor/reg-intelligence)
---
 
*This PRD documents the v1.0 open-source release of Reg Intelligence. It is intended as a portfolio artifact and reference implementation, not a production deployment specification.*
