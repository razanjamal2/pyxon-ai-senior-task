# ⚡ RazanAI – Think. Search. Answer.

An agentic AI system built with **LangChain**, **LangGraph**, **Groq**, and **RAG**.

## Features

| # | Feature | Status |
|---|---|---|
| 1 | Search Agent (Tavily) | ✅ |
| 2 | URL Fetching Agent | ✅ |
| 3 | Multi-Agent Swarm (LangGraph) | ✅ |
| 4 | RAG (FAISS vector store) | ✅ |
| 5 | Tests & Benchmarks | ✅ |
| 6 | Streamlit UI | ✅ |
| 7 | Docker | ✅ |

---

## Architecture

```
User Question
      │
      ▼
┌─────────────────────────────────────────────────────┐
│                 Streamlit UI (app.py)                │
│                                                      │
│   Tab 1: ReAct Agent          Tab 2: Swarm           │
│   ┌─────────────────┐         ┌──────────────────┐   │
│   │  agent_logic.py │         │  swarm_agent.py  │   │
│   │                 │         │                  │   │
│   │  1. RAG retrieve│         │ 1. Researcher    │   │
│   │  2. search_web  │         │    └─ search_web │   │
│   │  3. fetch_url   │         │ 2. Fetcher       │   │
│   │  4. RAG index   │         │    └─ fetch_url  │   │
│   │  5. LLM answer  │         │ 3. Synthesizer   │   │
│   └─────────────────┘         │    └─ LLM answer │   │
│                               └──────────────────┘   │
│                                                      │
│              RAG Layer (rag.py)                      │
│         FAISS vector store (in-memory)               │
└─────────────────────────────────────────────────────┘
         │                        │
         ▼                        ▼
   Tavily Search API         Any public URL
```

### Agents

**ReAct Agent (`agent_logic.py`)**
- Retrieves relevant context from RAG before answering
- Uses `search_web` (Tavily) and `process_data_source` (requests + BeautifulSoup)
- Indexes all search results and fetched URLs into FAISS for future queries
- Manual ReAct loop: Thought → Action → Observation → Final Answer

**Multi-Agent Swarm (`swarm_agent.py`)**
- Built with `langgraph.graph.StateGraph`
- 3 specialised agents:
  1. **Researcher** – searches the web via Tavily
  2. **Fetcher** – fetches any URL in the question
  3. **Synthesizer** – combines all data into a final answer
- Supervisor router drives transitions: `Researcher → Fetcher → Synthesizer → END`

**RAG Module (`rag.py`)**
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2` (free, runs locally)
- Vector store: FAISS (in-memory)
- Auto-indexes every search result and fetched URL
- Retrieves top-3 relevant chunks before each LLM call

---

## Setup

### Prerequisites
- Python 3.10+
- [Groq account](https://console.groq.com) – free tier
- [Tavily account](https://app.tavily.com) – free tier

### Install & Run

```bash
git clone <your-fork-url>
cd pyxon-ai-agent

pip install -r requirements.txt

streamlit run app.py
```

Open `http://localhost:8501`, enter your API keys in the sidebar, and start asking.

### Docker

```bash
docker build -t razanai .
docker run -p 8501:8501 \
  -e GROQ_API_KEY="gsk_..." \
  -e TAVILY_API_KEY="tvly-..." \
  razanai
```

### Run Tests

```bash
export GROQ_API_KEY="gsk_..."
export TAVILY_API_KEY="tvly-..."
python test_agents.py
```

---

## Example Questions & Behaviour

### ReAct Agent (Tab 1)

| Question | Behaviour |
|---|---|
| `What is the latest news about AI in 2025?` | Searches Tavily → indexes results → answers with sources |
| `Summarise https://api.github.com/zen` | Fetches URL → parses JSON → indexes → answers |
| `What is RAG in AI?` | Checks RAG store first → searches if needed → answers |

### Multi-Agent Swarm (Tab 2)

| Question | Behaviour |
|---|---|
| `What is LangGraph and why is it used?` | Researcher searches → Fetcher skips (no URL) → Synthesizer answers |
| `Analyse https://api.github.com/repos/langchain-ai/langchain` | Researcher searches → Fetcher retrieves URL → Synthesizer combines |

---

## Tech Stack

| Component | Technology |
|---|---|
| LLM | `llama-3.3-70b-versatile` via Groq (free) |
| Embeddings | `all-MiniLM-L6-v2` via sentence-transformers (local, free) |
| Vector Store | FAISS (in-memory) |
| Agent Framework | LangChain |
| Multi-Agent | LangGraph `StateGraph` |
| Web Search | Tavily |
| URL Parsing | requests + BeautifulSoup4 |
| UI | Streamlit |
| Container | Docker |

---

## Project Structure

```
pyxon-ai-agent/
├── app.py              # Streamlit UI (two tabs)
├── agent_logic.py      # ReAct Agent with RAG integration
├── swarm_agent.py      # LangGraph Multi-Agent Swarm
├── rag.py              # RAG module (FAISS + embeddings)
├── test_agents.py      # Tests & benchmarks
├── requirements.txt    # Dependencies
├── Dockerfile          # Container config
└── README.md
```

---

## Security Notes

- No hardcoded secrets — all credentials entered at runtime via UI or env vars
- For production: add URL allowlist, network policies, and private endpoints
- Docker secrets or Kubernetes Secrets recommended for production deployments
