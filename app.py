import streamlit as st
import os
from agent_logic import get_agent_executor
from swarm_agent import run_swarm

st.set_page_config(page_title="Pyxon AI | Agentic System", page_icon="🤖", layout="wide")

st.title("⚡ RazanAI – Think. Search. Answer.")
st.caption("Single ReAct Agent  •  Multi-Agent LangGraph Swarm  •  Powered by Llama 3 via Groq")

with st.sidebar:
    st.header("🔑 API Credentials")
    groq_key   = st.text_input("Groq API Key", type="password", help="console.groq.com → Free tier")
    tavily_key = st.text_input("Tavily API Key", type="password", help="app.tavily.com → Free tier")

    if groq_key and tavily_key:
        os.environ["TAVILY_API_KEY"] = tavily_key
        st.success("✅ Credentials saved!")
    else:
        st.warning("Enter both keys to enable the agents.")

    st.divider()
    st.markdown("""
**Architecture**
- **ReAct Agent** – Llama 3 + search + URL fetch
- **Swarm** – 3 agents via LangGraph
  - 🔍 Researcher → 🌐 Fetcher → ✍️ Synthesizer

**Models**
- LLM: `llama-3.3-70b-versatile` (Groq, free)
- Search: Tavily (free)
""")

tab1, tab2 = st.tabs(["⚡ ReAct Agent", "🐝 Multi-Agent Swarm"])

with tab1:
    st.subheader("ReAct Agent (Search + URL Fetch)")
    if "react_messages" not in st.session_state:
        st.session_state.react_messages = []

    for msg in st.session_state.react_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if user_input := st.chat_input("e.g. 'Latest AI news' or 'Summarise https://api.github.com/zen'", key="react_input"):
        if not groq_key or not tavily_key:
            st.error("Please enter both API keys in the sidebar.")
        else:
            st.session_state.react_messages.append({"role": "user", "content": user_input})
            with st.chat_message("user"):
                st.markdown(user_input)
            with st.chat_message("assistant"):
                try:
                    executor = get_agent_executor(groq_key)
                    with st.spinner("Agent is reasoning…"):
                        response = executor.invoke({"input": user_input})
                        ans = response["output"]
                        st.markdown(ans)
                        st.session_state.react_messages.append({"role": "assistant", "content": ans})
                except Exception as e:
                    st.error(f"Error: {e}")

with tab2:
    st.subheader("LangGraph Multi-Agent Swarm")
    st.caption("Researcher → Fetcher → Synthesizer")
    if "swarm_messages" not in st.session_state:
        st.session_state.swarm_messages = []

    for msg in st.session_state.swarm_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if swarm_input := st.chat_input("e.g. 'What is LangGraph?' or 'Analyse https://api.github.com/zen'", key="swarm_input"):
        if not groq_key or not tavily_key:
            st.error("Please enter both API keys in the sidebar.")
        else:
            st.session_state.swarm_messages.append({"role": "user", "content": swarm_input})
            with st.chat_message("user"):
                st.markdown(swarm_input)
            with st.chat_message("assistant"):
                try:
                    with st.spinner("Swarm collaborating… (Researcher → Fetcher → Synthesizer)"):
                        ans = run_swarm(swarm_input, groq_key)
                        st.markdown(ans)
                        st.session_state.swarm_messages.append({"role": "assistant", "content": ans})
                except Exception as e:
                    st.error(f"Swarm error: {e}")