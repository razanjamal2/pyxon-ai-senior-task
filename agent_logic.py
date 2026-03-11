import requests
import json
import re
from bs4 import BeautifulSoup
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain.tools import tool

# RAG integration
try:
    from rag import index_search_results, index_url_content, retrieve
    RAG_ENABLED = True
except ImportError:
    RAG_ENABLED = False


@tool
def search_web(query: str) -> str:
    """Searches the web for real-time information using Tavily."""
    search = TavilySearchResults(k=3)
    results = search.invoke(query)
    # Index results into RAG vector store
    if RAG_ENABLED and isinstance(results, list):
        try:
            index_search_results(results)
        except Exception:
            pass
    if isinstance(results, list):
        return "\n\n".join(
            f"Source: {r.get('url','')}\n{r.get('content','')}" for r in results
        )
    return str(results)


@tool
def process_data_source(url: str) -> str:
    """Fetches and parses content from a URL (HTML) or an API (JSON)."""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=15)
        if "application/json" in response.headers.get("Content-Type", ""):
            content = json.dumps(response.json())[:3000]
        else:
            soup = BeautifulSoup(response.text, "html.parser")
            content = soup.get_text(separator=" ")[:3000]
        # Index into RAG
        if RAG_ENABLED:
            try:
                index_url_content(url, content)
            except Exception:
                pass
        return content
    except Exception as e:
        return f"Error accessing source: {str(e)}"


TOOLS = {"search_web": search_web, "process_data_source": process_data_source}
TOOL_DESCRIPTIONS = """search_web(query): Search the web for real-time information.
process_data_source(url): Fetch and parse a URL (HTML page or JSON API)."""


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


def run_react(question: str, groq_api_key: str, max_iterations: int = 5) -> str:
    # RAG: retrieve relevant context before starting
    rag_context = ""
    if RAG_ENABLED:
        try:
            rag_context_raw = retrieve(question)
            if rag_context_raw:
                rag_context = f"\nRelevant context from previous searches:\n{rag_context_raw}\n"
        except Exception:
            pass

    system = (
        "You are a helpful assistant. Answer the question using the tools below.\n\n"
        f"Tools:\n{TOOL_DESCRIPTIONS}\n"
        f"{rag_context}\n"
        "Use this format strictly:\n"
        "Thought: your reasoning\n"
        "Action: tool_name\n"
        "Action Input: input to the tool\n"
        "Observation: tool result\n"
        "Thought: I now know the final answer\n"
        "Final Answer: your answer\n\n"
        f"Question: {question}\n"
        "Thought:"
    )
    scratchpad = ""
    for _ in range(max_iterations):
        output = call_groq(groq_api_key, system + scratchpad)
        scratchpad += output
        if "Final Answer:" in scratchpad:
            return scratchpad.split("Final Answer:")[-1].strip()
        action_match = re.search(r"Action:\s*(\w+)", scratchpad)
        input_match  = re.search(r"Action Input:\s*(.+)", scratchpad)
        if action_match and input_match:
            action_name  = action_match.group(1).strip()
            action_input = input_match.group(1).strip()
            tool_fn = TOOLS.get(action_name)
            if tool_fn:
                try:
                    observation = tool_fn.invoke(action_input)
                except Exception as e:
                    observation = f"Tool error: {e}"
            else:
                observation = f"Unknown tool: {action_name}"
            scratchpad += f"\nObservation: {observation}\nThought:"
        else:
            return output.strip()
    return scratchpad.split("Final Answer:")[-1].strip() if "Final Answer:" in scratchpad else scratchpad.strip()


class SimpleExecutor:
    def __init__(self, groq_api_key: str):
        self.groq_api_key = groq_api_key

    def invoke(self, inputs: dict) -> dict:
        answer = run_react(inputs["input"], self.groq_api_key)
        return {"output": answer}


def get_agent_executor(groq_api_key: str) -> SimpleExecutor:
    return SimpleExecutor(groq_api_key)
