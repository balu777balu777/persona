"""
app.py — Main Streamlit chat interface for the Persona-Adaptive Customer Support Agent.
"""

import json
import sys
import os
from pathlib import Path

import streamlit as st

# Allow imports from the project root
sys.path.insert(0, str(Path(__file__).parent))

from src.config import DATA_DIR, CHROMA_DB_DIR
from src.classifier import classify_customer_persona
from src.rag_pipeline import LocalRAGPipeline
from src.generator import generate_adaptive_response

# ── Page configuration ────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Persona-Adaptive Support Agent",
    page_icon="🤖",
    layout="wide",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
    .persona-badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 13px;
        font-weight: 600;
        margin-bottom: 6px;
    }
    .badge-technical  { background:#dbeafe; color:#1e40af; }
    .badge-frustrated { background:#fee2e2; color:#991b1b; }
    .badge-executive  { background:#d1fae5; color:#065f46; }
    .badge-escalated  { background:#fef3c7; color:#92400e; }
    .source-chip {
        display: inline-block;
        background: #f3f4f6;
        border: 1px solid #d1d5db;
        border-radius: 8px;
        padding: 2px 8px;
        font-size: 11px;
        margin-right: 4px;
        color: #374151;
    }
    .handoff-box {
        background: #fffbeb;
        border-left: 4px solid #f59e0b;
        padding: 12px 16px;
        border-radius: 4px;
        font-size: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Session state initialisation ──────────────────────────────────────────────

def init_session():
    defaults = {
        "messages": [],           # {role, content, meta}
        "rag": None,
        "kb_loaded": False,
        "frustration_turns": 0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session()

# ── RAG pipeline (cached across reruns) ──────────────────────────────────────

@st.cache_resource(show_spinner=False)
def get_rag_pipeline() -> LocalRAGPipeline:
    return LocalRAGPipeline(db_dir=CHROMA_DB_DIR)


def load_knowledge_base():
    rag = get_rag_pipeline()
    with st.spinner("📚 Indexing knowledge base documents…"):
        summary = rag.ingest_all_documents(DATA_DIR)
    total_chunks = sum(summary.values())
    st.session_state.rag = rag
    st.session_state.kb_loaded = True
    return summary, total_chunks


# ── Persona badge helper ──────────────────────────────────────────────────────

PERSONA_CSS = {
    "Technical Expert": "badge-technical",
    "Frustrated User":  "badge-frustrated",
    "Business Executive": "badge-executive",
}

def persona_badge(persona: str) -> str:
    css = PERSONA_CSS.get(persona, "badge-technical")
    icons = {
        "Technical Expert":   "⚙️",
        "Frustrated User":    "😤",
        "Business Executive": "💼",
    }
    return (
        f'<span class="persona-badge {css}">'
        f'{icons.get(persona, "🤖")} {persona}'
        f'</span>'
    )

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🤖 Support Agent")
    st.caption("Persona-Adaptive · RAG-Powered · Human Handoff")
    st.divider()

    # Knowledge base status
    if not st.session_state.kb_loaded:
        st.warning("Knowledge base not loaded.", icon="⚠️")
        if st.button("📥 Load Knowledge Base", use_container_width=True):
            summary, total = load_knowledge_base()
            st.success(f"Indexed {total} chunks from {len(summary)} documents.", icon="✅")
            st.rerun()
    else:
        rag = get_rag_pipeline()
        st.success(
            f"Knowledge base ready — {rag.collection_size()} chunks indexed.",
            icon="✅",
        )

    st.divider()

    # Persona detection info
    st.subheader("Persona Detection")
    st.markdown(
        "The agent automatically classifies each message into one of:\n"
        "- ⚙️ **Technical Expert**\n"
        "- 😤 **Frustrated User**\n"
        "- 💼 **Business Executive**"
    )

    st.divider()

    # Escalation triggers info
    st.subheader("Escalation Triggers")
    st.markdown(
        "Escalation occurs when:\n"
        "- Retrieval confidence < 0.45\n"
        "- Sensitive topics detected (billing disputes, refunds, legal)\n"
        "- Repeated frustration (3+ consecutive turns)\n"
        "- No relevant documents found"
    )

    st.divider()

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.frustration_turns = 0
        st.rerun()

    # Example queries
    st.subheader("📋 Example Queries")
    examples = [
        "What are the HTTP header parameters for bearer token auth?",
        "IT'S BEEN AN HOUR! Nothing is loading! Fix this now!!!",
        "What is our SLA uptime and when will billing disputes be resolved?",
        "I'm getting a database integration error causing internal 500 errors.",
        "My billing has duplicate charges. I demand a refund immediately!",
    ]
    for example in examples:
        if st.button(
            example[:55] + ("…" if len(example) > 55 else ""),
            use_container_width=True,
            key=f"ex_{hash(example)}",
        ):
            st.session_state["prefill"] = example
            st.rerun()

# ── Main area ─────────────────────────────────────────────────────────────────

st.title("💬 Customer Support Agent")
st.caption("Intelligent support powered by RAG + Persona-Adaptive AI")

if not st.session_state.kb_loaded:
    st.info(
        "👈 Please click **Load Knowledge Base** in the sidebar to start.",
        icon="ℹ️",
    )

# Render chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            meta = msg.get("meta", {})

            # Persona badge
            if meta.get("persona"):
                st.markdown(persona_badge(meta["persona"]), unsafe_allow_html=True)

            # Escalation badge
            if meta.get("escalated"):
                st.markdown(
                    '<span class="persona-badge badge-escalated">🚨 Escalated to Human Agent</span>',
                    unsafe_allow_html=True,
                )

            # Response text
            st.markdown(msg["content"])

            # Sources
            if meta.get("sources"):
                chips = " ".join(
                    f'<span class="source-chip">📄 {s}</span>'
                    for s in meta["sources"]
                )
                st.markdown(f"**Sources:** {chips}", unsafe_allow_html=True)

            # Confidence
            if meta.get("best_score") is not None:
                score = meta["best_score"]
                color = "green" if score >= 0.55 else ("orange" if score >= 0.45 else "red")
                st.markdown(
                    f"**Retrieval confidence:** :{color}[{score:.3f}]"
                )

            # Handoff JSON
            if meta.get("handoff"):
                with st.expander("📋 Human Handoff Summary (JSON)", expanded=False):
                    st.markdown(
                        f'<div class="handoff-box"><pre>{meta["handoff"]}</pre></div>',
                        unsafe_allow_html=True,
                    )

# ── Chat input ────────────────────────────────────────────────────────────────

# Handle prefill from example buttons
prefill = st.session_state.pop("prefill", "")

user_input = st.chat_input(
    "Type your support message…",
    disabled=not st.session_state.kb_loaded,
) or prefill

if user_input and st.session_state.kb_loaded:
    # Append user message
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            rag: LocalRAGPipeline = st.session_state.rag

            # Step 1: Classify persona
            classification = classify_customer_persona(user_input)
            persona = classification["persona"]
            cls_confidence = classification["confidence"]

            # Step 2: Retrieve context
            context_chunks = rag.retrieve_context(user_input)
            best_score = (
                max(c["score"] for c in context_chunks)
                if context_chunks else 0.0
            )

            # Step 3: Track frustration turns
            if persona == "Frustrated User":
                st.session_state.frustration_turns += 1
            else:
                st.session_state.frustration_turns = 0

            # Step 4: Generate adaptive response
            result = generate_adaptive_response(
                user_query=user_input,
                persona=persona,
                context_chunks=context_chunks,
                conversation_history=st.session_state.messages[:-1],
                frustration_turns=st.session_state.frustration_turns,
            )

        # Display
        st.markdown(persona_badge(persona), unsafe_allow_html=True)

        if result["escalated"]:
            st.markdown(
                '<span class="persona-badge badge-escalated">🚨 Escalated to Human Agent</span>',
                unsafe_allow_html=True,
            )

        st.markdown(result["response"])

        if result["sources_used"]:
            chips = " ".join(
                f'<span class="source-chip">📄 {s}</span>'
                for s in result["sources_used"]
            )
            st.markdown(f"**Sources:** {chips}", unsafe_allow_html=True)

        color = "green" if best_score >= 0.55 else ("orange" if best_score >= 0.45 else "red")
        st.markdown(f"**Retrieval confidence:** :{color}[{best_score:.3f}]")

        if result["handoff_summary"]:
            with st.expander("📋 Human Handoff Summary (JSON)", expanded=True):
                st.markdown(
                    f'<div class="handoff-box"><pre>{result["handoff_summary"]}</pre></div>',
                    unsafe_allow_html=True,
                )

    # Store in history
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": result["response"],
            "meta": {
                "persona": persona,
                "escalated": result["escalated"],
                "sources": result["sources_used"],
                "best_score": best_score,
                "handoff": result["handoff_summary"],
            },
        }
    )
