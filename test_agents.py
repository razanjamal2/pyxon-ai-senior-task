"""
Basic tests / benchmark for RazanAI agents.
Run with:  python test_agents.py
"""

import os
import sys
import time

# ── Helpers ───────────────────────────────────────────────────────────────────

def check_env():
    groq  = os.environ.get("GROQ_API_KEY", "")
    tavily = os.environ.get("TAVILY_API_KEY", "")
    if not groq or not tavily:
        print("❌ Set GROQ_API_KEY and TAVILY_API_KEY env vars before running tests.")
        sys.exit(1)
    return groq, tavily


def run_test(name: str, fn, *args):
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print('='*60)
    start = time.time()
    try:
        result = fn(*args)
        elapsed = time.time() - start
        assert result and len(result) > 10, "Response too short"
        print(f"✅ PASSED ({elapsed:.1f}s)")
        print(f"Answer preview: {result[:200]}...")
        return True
    except Exception as e:
        elapsed = time.time() - start
        print(f"❌ FAILED ({elapsed:.1f}s): {e}")
        return False


# ── Test cases ────────────────────────────────────────────────────────────────

def test_react_agent(groq_key, tavily_key):
    os.environ["TAVILY_API_KEY"] = tavily_key
    from agent_logic import get_agent_executor
    executor = get_agent_executor(groq_key)
    result = executor.invoke({"input": "What is LangChain?"})
    return result["output"]


def test_react_url(groq_key, tavily_key):
    os.environ["TAVILY_API_KEY"] = tavily_key
    from agent_logic import get_agent_executor
    executor = get_agent_executor(groq_key)
    result = executor.invoke({"input": "Fetch and summarise https://api.github.com/zen"})
    return result["output"]


def test_swarm(groq_key, tavily_key):
    os.environ["TAVILY_API_KEY"] = tavily_key
    from swarm_agent import run_swarm
    return run_swarm("What is LangGraph?", groq_key)


def test_rag_index_and_retrieve():
    from rag import index_documents, retrieve, clear_store
    clear_store()
    index_documents(
        ["LangGraph is a library for building stateful multi-agent systems.",
         "Tavily is a search API designed for AI agents."],
        ["doc1", "doc2"]
    )
    result = retrieve("What is LangGraph?")
    assert "LangGraph" in result, "RAG retrieval failed"
    return result


def test_groq_connection(groq_key):
    import requests
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
        json={"model": "llama-3.3-70b-versatile",
              "messages": [{"role": "user", "content": "Say hello in one word."}],
              "max_tokens": 10},
        timeout=30
    )
    data = resp.json()
    assert "choices" in data, f"Groq error: {data}"
    return data["choices"][0]["message"]["content"]


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    groq_key, tavily_key = check_env()

    results = []
    results.append(run_test("Groq API connection",         test_groq_connection, groq_key))
    results.append(run_test("RAG index and retrieve",      test_rag_index_and_retrieve))
    results.append(run_test("ReAct Agent – general Q&A",   test_react_agent, groq_key, tavily_key))
    results.append(run_test("ReAct Agent – URL fetch",     test_react_url,   groq_key, tavily_key))
    results.append(run_test("Multi-Agent Swarm",           test_swarm,       groq_key, tavily_key))

    passed = sum(results)
    total  = len(results)
    print(f"\n{'='*60}")
    print(f"RESULTS: {passed}/{total} tests passed")
    print('='*60)
    sys.exit(0 if passed == total else 1)
