# Persona-Adaptive Customer Support Agent

An intelligent AI-powered support agent that **automatically detects customer communication style** and adapts its response tone, depth, and format accordingly — built with Google Gemini, ChromaDB RAG, and Streamlit.

---

## Project Overview

This system classifies every incoming support message into one of three personas (**Technical Expert**, **Frustrated User**, **Business Executive**), retrieves grounded answers from a local knowledge base via Retrieval-Augmented Generation (RAG), generates persona-tuned responses, and escalates to a human agent whenever the query falls outside safe automated resolution bounds.

---

## Tech Stack

| Component | Tool / Library | Version |
|-----------|---------------|---------|
| Language | Python | 3.11+ |
| LLM + Embeddings | Google Gemini (`gemini-2.0-flash`, `text-embedding-004`) | `google-genai >= 0.1.0` |
| Vector Database | ChromaDB (persistent, cosine similarity) | `>= 0.4.0` |
| Document Chunking | LangChain `RecursiveCharacterTextSplitter` | `>= 0.1.0` |
| PDF Parsing | PyPDF | `>= 3.0.0` |
| Web UI | Streamlit | `>= 1.30.0` |
| Environment Management | python-dotenv | `>= 1.0.0` |

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Message                            │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│              STEP 1: Persona Classification                      │
│   Gemini structured JSON output → persona + confidence score    │
│   Personas: Technical Expert | Frustrated User | Exec           │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│              STEP 2: RAG Retrieval Pipeline                      │
│   Query → Gemini text-embedding-004 → Cosine Similarity Search  │
│   ChromaDB → Top-K (3) most relevant knowledge-base chunks      │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│              STEP 3: Escalation Check                            │
│   • Confidence < 0.45 → Escalate                                │
│   • Sensitive keyword detected (refund, billing, legal) → Esc.  │
│   • Frustration turns >= 3 → Escalate                           │
│   • No chunks retrieved → Escalate                              │
└──────────────────┬──────────────────────┬───────────────────────┘
                   │ No escalation        │ Escalate
                   ▼                      ▼
┌──────────────────────┐    ┌─────────────────────────────────────┐
│  STEP 4: Adaptive    │    │  STEP 5: Human Handoff              │
│  Response Generation │    │  Generate structured JSON summary:  │
│                      │    │  persona, issue, sources used,      │
│  Persona-specific    │    │  confidence score, next steps       │
│  system prompt +     │    └─────────────────────────────────────┘
│  injected context    │
│  → Gemini response   │
└──────────────────────┘
```

---

## Persona Detection Strategy

**Classification method:** Gemini `gemini-2.0-flash` with structured JSON output (`response_mime_type="application/json"`) and a `response_schema` that enforces one of the three persona labels.

**Prompt design:** A system instruction describes the lexical, tonal, and semantic markers for each persona:
- *Technical Expert*: API jargon, log references, configuration parameters, root-cause questions.
- *Frustrated User*: Emotional language, exclamation marks, urgency indicators, repeated complaints.
- *Business Executive*: ROI-focused language, SLA references, timeline questions, brevity preference.

**Temperature:** Set to `0.1` for deterministic, consistent classification.

**Output:** `{"persona": "...", "confidence": 0.0–1.0, "reasoning": "..."}`

---

## RAG Pipeline Design

### Chunking Strategy
- **Splitter:** `RecursiveCharacterTextSplitter` — splits on `\n\n`, then `\n`, then spaces, preserving semantic boundaries.
- **Chunk size:** 500 characters — focused enough for a single topic, large enough for context.
- **Overlap:** 50 characters — prevents critical information from being split across chunk boundaries.

### Embedding Model
Google Gemini `text-embedding-004` — 768-dimensional dense vectors, state-of-the-art semantic representation.

### Vector Database
ChromaDB with `hnsw:space=cosine` — persistent local storage, no re-indexing between sessions.

### Retrieval Strategy
1. Embed the user query using the same `text-embedding-004` model.
2. Cosine similarity search against all indexed chunks.
3. Return Top-K=3 chunks with their similarity scores (converted from ChromaDB distance: `score = 1 - distance`).
4. Chunks are passed as grounded context into the response generation prompt.

---

## Escalation Logic

| Trigger | Condition | Action |
|---------|-----------|--------|
| Low confidence | Best retrieval score < 0.45 | Escalate + handoff JSON |
| No documents | Empty retrieval results | Escalate + handoff JSON |
| Sensitive topic | Keywords: refund, billing dispute, legal, fraud, account deletion, etc. | Escalate + handoff JSON |
| Repeated frustration | 3+ consecutive Frustrated User turns | Escalate + handoff JSON |

**Configurable:** All thresholds and sensitive keyword lists are in `src/config.py`.

**Handoff JSON fields:** `escalation_reason`, `persona`, `issue_summary`, `retrieval_confidence`, `documents_retrieved`, `conversation_history`, `attempted_steps`, `recommended_next_steps`.

---

## Project Structure

```
persona-support-agent/
├── data/
│   ├── api_troubleshooting.md        # API auth and error guide
│   ├── billing_policy.txt            # Billing, refunds, SLA credits
│   ├── account_management.md         # Account settings, 2FA, SSO
│   ├── database_integration.md       # DB connectors and errors
│   ├── uptime_sla_policy.txt         # Uptime SLA and incident response
│   └── password_reset_guide.pdf      # Password recovery (required PDF)
│
├── src/
│   ├── __init__.py
│   ├── config.py        # All thresholds, model names, constants
│   ├── classifier.py    # Gemini-based persona classification
│   ├── rag_pipeline.py  # Document ingestion, embedding, retrieval
│   ├── generator.py     # Adaptive response generation + escalation check
│   └── escalator.py     # Escalation triggers and handoff JSON builder
│
├── app.py               # Streamlit chat UI
├── cli.py               # Command-line interface fallback
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/balu777balu777/persona-support-agent.git
cd persona-support-agent
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
# Edit .env and add your Gemini API key
```

### 5. Run the Streamlit UI

```bash
streamlit run app.py
```

### 6. (Alternative) Run the CLI

```bash
python cli.py
```

---

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GEMINI_API_KEY` | Google Gemini API key from [aistudio.google.com](https://aistudio.google.com) | ✅ Yes |

---

## Example Queries

| # | Query | Expected Persona | Expected Behavior |
|---|-------|-----------------|-------------------|
| 1 | `"What are the HTTP header parameters for bearer token authentication?"` | Technical Expert | Returns HTTP header details, API error codes, code examples |
| 2 | `"IT'S BEEN AN HOUR and nothing loads! This is ridiculous!!!"` | Frustrated User | Empathetic opening, simple numbered steps, reassurance |
| 3 | `"What is our SLA uptime commitment and when will billing disputes be resolved?"` | Business Executive | Concise, impact-focused, timeline included |
| 4 | `"I'm getting internal 500 errors from the database integration."` | Technical Expert | Root cause analysis, diagnostic steps, log checks |
| 5 | `"My billing has duplicate charges. I demand a full refund immediately!"` | Frustrated User | **Escalation triggered** — billing + sensitive keyword, handoff JSON generated |

---

## Known Limitations

1. **No conversation memory across sessions** — ChromaDB persists the knowledge base, but chat history is per-session only.
2. **PDF extraction quality** — Scanned/image-based PDFs may not extract text correctly; text-based PDFs work well.
3. **Embedding cost** — Each ingestion run calls the Gemini Embedding API per chunk; large knowledge bases incur API costs.
4. **Single language** — Currently English only; multi-language persona detection requires additional prompt engineering.
5. **Gemini API rate limits** — High-volume usage may hit rate limits; exponential backoff is implemented in `generator.py`.

### Future Improvements

- LangGraph-based multi-agent workflow with specialist sub-agents per persona
- Persistent conversation memory with SQLite or Redis
- Real-time sentiment scoring across multi-turn conversations
- Dashboard with analytics (persona distribution, escalation rate, confidence trends)
- Human approval workflow with a review queue UI
"# persona" 
"# persona" 
