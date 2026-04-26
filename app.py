"""
app.py — Reg Intelligence · Streamlit UI
AI Governance Compliance Assistant powered by EU AI Act, NIST AI RMF, and India DPDP Act
"""

import streamlit as st
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from ingest import ingest_corpus, get_collection, CORPUS_DIR
from agent import run_agent

# ── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Reg Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
}

.main-header {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 2rem;
    font-weight: 500;
    letter-spacing: -0.02em;
    color: #0f172a;
    margin-bottom: 0;
}
.main-sub {
    font-size: 0.9rem;
    color: #64748b;
    margin-top: 4px;
    font-family: 'IBM Plex Mono', monospace;
}
.corpus-badge {
    display: inline-block;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    padding: 2px 8px;
    font-size: 0.75rem;
    font-family: 'IBM Plex Mono', monospace;
    color: #334155;
    margin-right: 6px;
}
.confidence-high {
    background: #dcfce7; color: #166534;
    border: 1px solid #bbf7d0;
    border-radius: 6px; padding: 6px 14px;
    font-weight: 500; font-size: 0.85rem;
    display: inline-block;
}
.confidence-medium {
    background: #fef9c3; color: #854d0e;
    border: 1px solid #fef08a;
    border-radius: 6px; padding: 6px 14px;
    font-weight: 500; font-size: 0.85rem;
    display: inline-block;
}
.confidence-low {
    background: #fee2e2; color: #991b1b;
    border: 1px solid #fecaca;
    border-radius: 6px; padding: 6px 14px;
    font-weight: 500; font-size: 0.85rem;
    display: inline-block;
}
.confidence-escalate {
    background: #f3e8ff; color: #6b21a8;
    border: 1px solid #e9d5ff;
    border-radius: 6px; padding: 6px 14px;
    font-weight: 500; font-size: 0.85rem;
    display: inline-block;
}
.risk-badge-prohibited { background: #fef2f2; color: #dc2626; border: 1px solid #fecaca; border-radius: 4px; padding: 2px 10px; font-size: 0.8rem; font-family: 'IBM Plex Mono', monospace; }
.risk-badge-high { background: #fff7ed; color: #c2410c; border: 1px solid #fed7aa; border-radius: 4px; padding: 2px 10px; font-size: 0.8rem; font-family: 'IBM Plex Mono', monospace; }
.risk-badge-limited { background: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; border-radius: 4px; padding: 2px 10px; font-size: 0.8rem; font-family: 'IBM Plex Mono', monospace; }
.risk-badge-general { background: #f8fafc; color: #475569; border: 1px solid #e2e8f0; border-radius: 4px; padding: 2px 10px; font-size: 0.8rem; font-family: 'IBM Plex Mono', monospace; }

.citation-card {
    background: #f8fafc;
    border-left: 3px solid #6366f1;
    padding: 8px 14px;
    margin: 6px 0;
    border-radius: 0 6px 6px 0;
    font-size: 0.82rem;
    font-family: 'IBM Plex Mono', monospace;
}
.step-item {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.78rem;
    color: #64748b;
    padding: 3px 0;
    border-bottom: 1px solid #f1f5f9;
}
.escalation-box {
    background: #faf5ff;
    border: 1px solid #d8b4fe;
    border-radius: 8px;
    padding: 16px 20px;
    margin: 12px 0;
}
.score-bar-wrap {
    background: #f1f5f9;
    border-radius: 99px;
    height: 8px;
    margin-top: 6px;
}
.score-bar-fill {
    height: 8px;
    border-radius: 99px;
    transition: width 0.4s ease;
}
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────
def risk_badge(tier: str) -> str:
    tier_lower = tier.lower()
    if "prohibited" in tier_lower:
        return f'<span class="risk-badge-prohibited">🚫 {tier}</span>'
    elif "high" in tier_lower:
        return f'<span class="risk-badge-high">⚠️ {tier}</span>'
    elif "limited" in tier_lower:
        return f'<span class="risk-badge-limited">ℹ️ {tier}</span>'
    return f'<span class="risk-badge-general">· {tier}</span>'


def confidence_badge(label: str, score: float) -> str:
    label_lower = label.lower()
    if label_lower == "high":
        cls = "confidence-high"
        icon = "✅"
    elif label_lower == "medium":
        cls = "confidence-medium"
        icon = "⚡"
    elif label_lower == "escalate":
        cls = "confidence-escalate"
        icon = "🔺"
    else:
        cls = "confidence-low"
        icon = "⚠️"
    score_pct = f" · {int(score*100)}%" if score > 0 else ""
    return f'<span class="{cls}">{icon} {label} confidence{score_pct}</span>'


def score_bar(score: float) -> str:
    pct = int(score * 100)
    color = "#22c55e" if score >= 0.8 else "#f59e0b" if score >= 0.65 else "#ef4444"
    return f"""
<div class="score-bar-wrap">
  <div class="score-bar-fill" style="width:{pct}%;background:{color}"></div>
</div>
<div style="font-size:0.75rem;color:#64748b;margin-top:2px;font-family:'IBM Plex Mono',monospace;">Grounding score: {score:.2f}</div>
"""


# ── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🛡️ Reg Intelligence")
    st.markdown("**AI Governance Compliance Assistant**")
    st.divider()

    st.markdown("**Corpus**")
    for label in ["EU AI Act", "NIST AI RMF", "India DPDP Act 2023"]:
        st.markdown(f'<span class="corpus-badge">{label}</span>', unsafe_allow_html=True)

    st.divider()
    st.markdown("**Risk Classification**")
    st.markdown("""
- 🚫 **Prohibited** → Article 5 practices  
- ⚠️ **High Risk** → Annex III systems  
- ℹ️ **Limited Risk** → Transparency obligations  
- · **General** → Other queries
""")
    st.divider()

    # Corpus status
    pdf_count = len(list(CORPUS_DIR.glob("*.pdf"))) if CORPUS_DIR.exists() else 0
    if pdf_count == 0:
        st.warning("⚠️ No corpus PDFs found. Add PDFs to `/corpus` and click **Ingest Corpus**.")
    else:
        st.success(f"✅ {pdf_count} PDF(s) in corpus")

    if st.button("⚙️ Ingest / Re-ingest Corpus", use_container_width=True):
        with st.spinner("Ingesting corpus..."):
            ingest_corpus(force=True)
        st.success("Corpus ingested!")

    st.divider()
    st.markdown("**Sample queries**")
    sample_queries = [
        "Is a CV screening AI system high-risk under the EU AI Act?",
        "What obligations apply to providers of high-risk AI systems?",
        "Can an AI system score citizens for social credit purposes in the EU?",
        "What does NIST AI RMF say about AI risk governance?",
        "How does the India DPDP Act treat automated decision-making?",
    ]
    for q in sample_queries:
        if st.button(q, key=q, use_container_width=True):
            st.session_state["prefill_query"] = q


# ── Main area ──────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">Reg Intelligence</div>', unsafe_allow_html=True)
st.markdown('<div class="main-sub">Agentic AI Governance Compliance · EU AI Act · NIST AI RMF · India DPDP Act</div>', unsafe_allow_html=True)
st.markdown("")

# Query input
prefill = st.session_state.pop("prefill_query", "")
query = st.text_area(
    "Ask a compliance question",
    value=prefill,
    placeholder="e.g. Is a recruitment AI system considered high-risk under the EU AI Act?",
    height=90,
    label_visibility="collapsed",
)

col1, col2 = st.columns([1, 5])
with col1:
    run_btn = st.button("▶ Run Agent", type="primary", use_container_width=True)

# ── Agent execution ────────────────────────────────────────────────────────
if run_btn and query.strip():
    # Check corpus
    pdf_count = len(list(CORPUS_DIR.glob("*.pdf"))) if CORPUS_DIR.exists() else 0
    if pdf_count == 0:
        st.error("No corpus PDFs found. Please add PDFs to the `/corpus` folder and ingest them first.")
        st.stop()

    try:
        collection = get_collection()
    except Exception:
        with st.spinner("Initialising corpus for first run..."):
            collection = ingest_corpus(force=False)

    with st.spinner("Agent thinking..."):
        state = run_agent(query.strip(), collection)

    # ── Results layout ─────────────────────────────────────────────────────
    st.divider()

    left_col, right_col = st.columns([3, 1])

    with left_col:
        # Escalation path
        if state.escalate:
            st.markdown(f"""
<div class="escalation-box">
<strong>🔺 Escalation Required</strong><br><br>
{state.escalation_reason}
<br><br>
<em>This query has been flagged and routed to compliance review. No generated answer is provided to avoid misleading guidance on a prohibited practice.</em>
</div>
""", unsafe_allow_html=True)
        else:
            # Answer
            st.markdown("#### Answer")
            st.markdown(state.final_answer)

            # Citations
            if state.citations:
                st.markdown("#### Sources")
                for cit in state.citations:
                    ref = f" · {cit['article_ref']}" if cit['article_ref'] else ""
                    st.markdown(
                        f'<div class="citation-card">📄 <strong>{cit["source"]}</strong>{ref} · p.{cit["page"]} · similarity {cit["score"]:.2f}</div>',
                        unsafe_allow_html=True,
                    )

    with right_col:
        st.markdown("#### Metadata")

        # Risk tier
        st.markdown("**EU AI Act Risk Tier**")
        st.markdown(risk_badge(state.risk_tier or "Unclassified"), unsafe_allow_html=True)
        st.markdown("")

        # Confidence
        st.markdown("**Confidence**")
        st.markdown(
            confidence_badge(state.confidence_label, state.grounding_score),
            unsafe_allow_html=True,
        )
        st.markdown("")

        # Grounding score bar
        if state.grounding_score > 0:
            st.markdown(score_bar(state.grounding_score), unsafe_allow_html=True)
        st.markdown("")

        # Jurisdictions
        if state.jurisdiction_flags:
            st.markdown("**Jurisdictions**")
            st.markdown(" · ".join(state.jurisdiction_flags))
        st.markdown("")

        # Retry info
        if state.retry_count > 0:
            st.markdown(f"**Retries:** {state.retry_count}")

    # Agent reasoning trace
    with st.expander("🔍 Agent reasoning trace", expanded=False):
        for step in state.steps:
            st.markdown(f'<div class="step-item">{step}</div>', unsafe_allow_html=True)

elif run_btn and not query.strip():
    st.warning("Please enter a question.")

# ── Footer ─────────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    '<div style="font-size:0.75rem;color:#94a3b8;font-family:IBM Plex Mono,monospace;">'
    'Reg Intelligence · Built with Anthropic Claude · ChromaDB · Streamlit · '
    '<a href="https://github.com/xvor/Reg-Intelligence" target="_blank" style="color:#94a3b8;">GitHub</a>'
    '</div>',
    unsafe_allow_html=True,
)
