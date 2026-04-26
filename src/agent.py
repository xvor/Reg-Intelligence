"""
agent.py — PrivacyGuard Agentic RAG loop
Multi-step reasoning: retrieve → governance pre-check → generate → evaluate → self-correct
"""

import os
import json
import re
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv
import anthropic

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
MODEL = "claude-sonnet-4-5"
MAX_RETRIES = 2

EU_AI_ACT_RISK_KEYWORDS = {
    "prohibited": [
        "subliminal", "social scoring", "real-time biometric", "exploit vulnerabilities",
        "manipulate", "prohibited practice", "article 5",
    ],
    "high_risk": [
        "recruitment", "employment", "credit scoring", "critical infrastructure",
        "education", "law enforcement", "migration", "justice", "annex iii",
        "high-risk", "high risk",
    ],
    "limited_risk": [
        "chatbot", "emotion recognition", "deepfake", "transparency obligation",
    ],
}


@dataclass
class RetrievedChunk:
    text: str
    source: str
    article_ref: str
    page: int
    score: float


@dataclass
class AgentState:
    query: str
    refined_query: str = ""
    retrieved_chunks: list[RetrievedChunk] = field(default_factory=list)
    generated_answer: str = ""
    grounding_score: float = 0.0
    risk_tier: str = ""
    jurisdiction_flags: list[str] = field(default_factory=list)
    is_prohibited: bool = False
    escalate: bool = False
    escalation_reason: str = ""
    citations: list[dict] = field(default_factory=list)
    retry_count: int = 0
    steps: list[str] = field(default_factory=list)
    final_answer: str = ""
    confidence_label: str = ""


def _log(state: AgentState, msg: str):
    state.steps.append(msg)


# ── Step 1: Analyze query ──────────────────────────────────────────────────
def analyze_query(state: AgentState) -> bool:
    """Decide if retrieval is needed. Returns True if retrieval required."""
    _log(state, "🔍 Analyzing query...")
    prompt = f"""You are an AI governance compliance assistant.
Decide if the following question requires retrieving from policy documents (EU AI Act, NIST AI RMF, India DPDP Act).
Answer with JSON only: {{"needs_retrieval": true/false, "reason": "..."}}

Question: {state.query}"""

    resp = client.messages.create(
        model=MODEL,
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    try:
        raw = re.sub(r"```json|```", "", resp.content[0].text).strip()
        data = json.loads(raw)
        needs = data.get("needs_retrieval", True)
    except Exception:
        needs = True

    _log(state, f"   Retrieval needed: {needs}")
    return needs


# ── Step 2: Query transformation ──────────────────────────────────────────
def transform_query(state: AgentState) -> str:
    """Rewrite the query to be more effective for hybrid retrieval."""
    _log(state, "✏️  Transforming query for retrieval...")
    q = state.refined_query or state.query
    prompt = f"""Rewrite this question to maximize recall from EU AI Act, NIST AI RMF, and India DPDP Act documents.
Include relevant legal/technical terms. Return only the rewritten query, nothing else.

Original: {q}"""

    resp = client.messages.create(
        model=MODEL,
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}],
    )
    transformed = resp.content[0].text.strip()
    _log(state, f"   Transformed: {transformed}")
    return transformed


# ── Step 3: Hybrid retrieval ──────────────────────────────────────────────
def retrieve(state: AgentState, collection, query: str, n_results: int = 6) -> list[RetrievedChunk]:
    """Retrieve top-K chunks from ChromaDB using semantic similarity."""
    _log(state, f"📚 Retrieving top-{n_results} chunks...")
    try:
        results = collection.query(
            query_texts=[query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )
        chunks = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            score = round(1 - dist, 3)  # cosine similarity
            chunks.append(RetrievedChunk(
                text=doc,
                source=meta.get("source", "Unknown"),
                article_ref=meta.get("article_ref", ""),
                page=meta.get("page", 0),
                score=score,
            ))
        _log(state, f"   Retrieved {len(chunks)} chunks from: {set(c.source for c in chunks)}")
        return chunks
    except Exception as e:
        _log(state, f"   Retrieval error: {e}")
        return []


# ── Step 4: AI Governance Pre-check ──────────────────────────────────────
def governance_precheck(state: AgentState) -> bool:
    """
    Check if the query touches prohibited AI practices or requires escalation.
    Returns True if safe to proceed, False if escalation needed.
    """
    _log(state, "🛡️  Running AI governance pre-check...")
    q_lower = (state.query + " " + state.refined_query).lower()

    # Keyword-based tier detection
    if any(kw in q_lower for kw in EU_AI_ACT_RISK_KEYWORDS["prohibited"]):
        state.risk_tier = "Prohibited"
        state.is_prohibited = True
        state.escalate = True
        state.escalation_reason = (
            "This query involves a practice that may be prohibited under EU AI Act Article 5. "
            "This requires legal review before any implementation guidance can be provided."
        )
        _log(state, f"   ⚠️  Risk tier: PROHIBITED — escalating")
        return False

    if any(kw in q_lower for kw in EU_AI_ACT_RISK_KEYWORDS["high_risk"]):
        state.risk_tier = "High Risk"
        _log(state, "   Risk tier: HIGH RISK — proceeding with caveats")
    elif any(kw in q_lower for kw in EU_AI_ACT_RISK_KEYWORDS["limited_risk"]):
        state.risk_tier = "Limited Risk"
        _log(state, "   Risk tier: LIMITED RISK")
    else:
        state.risk_tier = "Unclassified / General"
        _log(state, "   Risk tier: GENERAL")

    # Jurisdiction detection
    jurisdictions = []
    if any(w in q_lower for w in ["eu", "europe", "gdpr", "ai act"]):
        jurisdictions.append("EU")
    if any(w in q_lower for w in ["india", "dpdp", "indian"]):
        jurisdictions.append("India")
    if any(w in q_lower for w in ["nist", "us", "united states", "american"]):
        jurisdictions.append("US")
    state.jurisdiction_flags = jurisdictions or ["General"]
    _log(state, f"   Jurisdictions: {state.jurisdiction_flags}")
    return True


# ── Step 5: Sufficiency check ─────────────────────────────────────────────
def check_sufficiency(state: AgentState) -> bool:
    """Check if retrieved chunks are sufficient to answer the query."""
    if not state.retrieved_chunks:
        return False
    avg_score = sum(c.score for c in state.retrieved_chunks) / len(state.retrieved_chunks)
    sufficient = avg_score > 0.25 and len(state.retrieved_chunks) >= 2
    _log(state, f"   Sufficiency check: avg_score={avg_score:.2f}, sufficient={sufficient}")
    return sufficient


# ── Step 6: Generate answer ───────────────────────────────────────────────
def generate_answer(state: AgentState) -> str:
    """Generate a grounded answer from retrieved chunks."""
    _log(state, "💬 Generating grounded answer...")

    context_parts = []
    for i, chunk in enumerate(state.retrieved_chunks[:5], 1):
        ref = f" [{chunk.article_ref}]" if chunk.article_ref else ""
        context_parts.append(f"[{i}] Source: {chunk.source}{ref} (p.{chunk.page})\n{chunk.text}")

    context = "\n\n---\n\n".join(context_parts)

    risk_note = f"\n\nNote: This query has been classified as **{state.risk_tier}** under the EU AI Act risk framework." if state.risk_tier != "Unclassified / General" else ""

    system = """You are an AI governance compliance expert specializing in the EU AI Act, NIST AI RMF, and India DPDP Act.
Answer ONLY based on the provided source documents. 
- Always cite the source and article/section when making a claim.
- If the documents don't contain sufficient information, say so clearly.
- Do not hallucinate legal provisions or article numbers.
- Be precise and structured."""

    user = f"""Question: {state.query}
{risk_note}

Source Documents:
{context}

Provide a clear, structured answer with citations. Format citations as [Source, Article/Section]."""

    resp = client.messages.create(
        model=MODEL,
        max_tokens=800,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    answer = resp.content[0].text.strip()
    _log(state, "   Answer generated.")
    return answer


# ── Step 7: Grounding evaluation (RAG triad) ─────────────────────────────
def evaluate_answer(state: AgentState) -> float:
    """Score the answer on faithfulness, relevance, and groundedness (0–1)."""
    _log(state, "📊 Evaluating answer (RAG triad check)...")

    context = "\n".join(c.text[:300] for c in state.retrieved_chunks[:4])
    prompt = f"""Evaluate this AI compliance answer on three dimensions. Return JSON only.

Question: {state.query}
Answer: {state.generated_answer}
Source context (excerpts): {context}

Score each 0.0-1.0:
- faithfulness: Does the answer stay within what the sources say?
- relevance: Does it answer the actual question?
- groundedness: Are claims traceable to specific sources?

Return: {{"faithfulness": 0.0, "relevance": 0.0, "groundedness": 0.0, "issues": "..."}}"""

    resp = client.messages.create(
        model=MODEL,
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    try:
        raw = re.sub(r"```json|```", "", resp.content[0].text).strip()
        scores = json.loads(raw)
        composite = round(
            scores.get("faithfulness", 0) * 0.4
            + scores.get("relevance", 0) * 0.3
            + scores.get("groundedness", 0) * 0.3,
            2,
        )
        _log(state, f"   Scores: faithfulness={scores.get('faithfulness')}, relevance={scores.get('relevance')}, groundedness={scores.get('groundedness')} → composite={composite}")
        return composite
    except Exception:
        _log(state, "   Evaluation parse failed, defaulting to 0.5")
        return 0.5


# ── Step 8: Query rewrite for self-correction ────────────────────────────
def rewrite_query(state: AgentState) -> str:
    """Rewrite the query after a failed evaluation to improve retrieval."""
    _log(state, "🔄 Rewriting query for retry...")
    prompt = f"""The previous retrieval did not produce a well-grounded answer for:

Original question: {state.query}
Previous attempt: {state.generated_answer[:300]}

Rewrite the query to be more specific and retrieve better source material from the EU AI Act, NIST AI RMF, or India DPDP Act.
Return only the rewritten query."""

    resp = client.messages.create(
        model=MODEL,
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}],
    )
    new_q = resp.content[0].text.strip()
    _log(state, f"   Rewritten: {new_q}")
    return new_q


# ── Main agent loop ────────────────────────────────────────────────────────
def run_agent(query: str, collection) -> AgentState:
    """Main agentic RAG loop. Returns final AgentState with answer and metadata."""
    state = AgentState(query=query)
    _log(state, f"🚀 Starting PrivacyGuard RAG agent for: '{query}'")

    # Step 1: Do we need retrieval?
    needs_retrieval = analyze_query(state)

    while True:
        if needs_retrieval:
            # Step 2: Transform query
            transformed = transform_query(state)
            state.refined_query = transformed

            # Step 3: Retrieve
            state.retrieved_chunks = retrieve(state, collection, transformed)

            # Step 4: Governance pre-check
            safe = governance_precheck(state)
            if not safe:
                state.final_answer = state.escalation_reason
                state.confidence_label = "Escalate"
                _log(state, "🚨 Escalating — prohibited practice detected.")
                return state

            # Sufficiency check
            if not check_sufficiency(state):
                if state.retry_count < MAX_RETRIES:
                    state.retry_count += 1
                    state.refined_query = rewrite_query(state)
                    _log(state, f"   Insufficient context. Retry {state.retry_count}/{MAX_RETRIES}...")
                    continue
                else:
                    state.final_answer = "I was unable to find sufficient grounded information in the corpus to answer this question confidently. Please consult the original policy documents or a qualified compliance expert."
                    state.confidence_label = "Insufficient"
                    state.grounding_score = 0.0
                    _log(state, "❌ Max retries reached. Returning fallback.")
                    return state
        else:
            # Direct answer without retrieval (factual/general)
            governance_precheck(state)

        # Step 5: Generate
        state.generated_answer = generate_answer(state)

        # Step 6: Evaluate
        state.grounding_score = evaluate_answer(state)

        if state.grounding_score >= 0.65:
            state.final_answer = state.generated_answer
            if state.grounding_score >= 0.80:
                state.confidence_label = "High"
            else:
                state.confidence_label = "Medium"
            _log(state, f"✅ Answer accepted. Confidence: {state.confidence_label} ({state.grounding_score})")
            break
        else:
            if state.retry_count < MAX_RETRIES:
                state.retry_count += 1
                state.refined_query = rewrite_query(state)
                _log(state, f"   Low grounding score ({state.grounding_score}). Retry {state.retry_count}/{MAX_RETRIES}...")
                needs_retrieval = True
            else:
                state.final_answer = state.generated_answer
                state.confidence_label = "Low"
                _log(state, f"⚠️  Max retries. Returning low-confidence answer ({state.grounding_score}).")
                break

    # Build citations from retrieved chunks
    seen = set()
    for chunk in state.retrieved_chunks:
        key = f"{chunk.source}|{chunk.article_ref}"
        if key not in seen:
            seen.add(key)
            state.citations.append({
                "source": chunk.source,
                "article_ref": chunk.article_ref,
                "page": chunk.page,
                "score": chunk.score,
            })

    return state
