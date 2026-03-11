import re
import requests
import json
from typing import Literal, TypedDict
from bs4 import BeautifulSoup
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain.tools import tool
from langgraph.graph import StateGraph, END


@tool
def search_web(query: str) -> str:
    """Search the web for real-time information using Tavily."""
    search = TavilySearchResults(k=3)
    results = search.invoke(query)
    if isinstance(results, list):
        return "\n\n".join(
            f"Source: {r.get('url','')}\n{r.get('content','')}" for r in results
        )
    return str(results)


@tool
def fetch_url(url: str) -> str:
    """Fetch and parse content from a URL."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=15)
        ct = resp.headers.get("Content-Type", "")
        if "application/json" in ct:
            return json.dumps(resp.json())[:3000]
        soup = BeautifulSoup(resp.text, "html.parser")
        return soup.get_text(separator=" ")[:3000]
    except Exception as exc:
        return f"Error fetching URL: {exc}"


def call_groq(groq_api_key: str, prompt: str) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {groq_api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 512,
        "temperature": 0.1
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=60)
    data = resp.json()
    if "choices" in data:
        return data["choices"][0]["message"]["content"].strip()
    if "error" in data:
        return f"Groq API Error: {data['error']}"
    return str(data)


class SwarmState(TypedDict):
    question: str
    search_results: str
    fetched_content: str
    final_answer: str
    next: str


def researcher_node(state: SwarmState, groq_api_key: str) -> SwarmState:
    try:
        state["search_results"] = str(search_web.invoke(state["question"]))
    except Exception as e:
        state["search_results"] = f"Search error: {e}"
    state["next"] = "fetcher"
    return state


def fetcher_node(state: SwarmState, groq_api_key: str) -> SwarmState:
    url_match = re.search(r"https?://\S+", state["question"])
    if url_match:
        state["fetched_content"] = fetch_url.invoke(url_match.group(0))
    else:
        state["fetched_content"] = "No URL found in question."
    state["next"] = "synthesizer"
    return state


def synthesizer_node(state: SwarmState, groq_api_key: str) -> SwarmState:
    prompt = (
        "You are a helpful assistant. Use the research below to answer the question clearly.\n\n"
        f"Question: {state['question']}\n\n"
        f"Web Search Results:\n{state['search_results'][:2000]}\n\n"
        f"Fetched URL Content:\n{state['fetched_content'][:1000]}\n\n"
        "Provide a clear, concise answer:"
    )
    state["final_answer"] = call_groq(groq_api_key, prompt)
    state["next"] = "__end__"
    return state


def supervisor_router(state: SwarmState) -> Literal["researcher", "fetcher", "synthesizer", "__end__"]:
    nxt = state.get("next", "researcher")
    if nxt in (END, "__end__"):
        return "__end__"
    return nxt  # type: ignore


def build_swarm(groq_api_key: str):
    graph = StateGraph(SwarmState)
    graph.add_node("researcher",  lambda s: researcher_node(s, groq_api_key))
    graph.add_node("fetcher",     lambda s: fetcher_node(s, groq_api_key))
    graph.add_node("synthesizer", lambda s: synthesizer_node(s, groq_api_key))
    graph.set_entry_point("researcher")
    graph.add_conditional_edges("researcher",  supervisor_router)
    graph.add_conditional_edges("fetcher",     supervisor_router)
    graph.add_conditional_edges("synthesizer", supervisor_router)
    return graph.compile()


def run_swarm(question: str, groq_api_key: str) -> str:
    swarm = build_swarm(groq_api_key)
    result = swarm.invoke({
        "question": question,
        "search_results": "",
        "fetched_content": "",
        "final_answer": "",
        "next": "researcher",
    })
    return result.get("final_answer", "No answer produced.")
