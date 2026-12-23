"""Streamlit GUI chatbot connected to multiple local and remote MCP servers using Gemini."""

import asyncio
import json
import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
MATH_SERVER_PATH = str(BASE_DIR / "math_server.py")

SERVERS = {
    "math": {
        "transport": "stdio",
        "command": sys.executable,
        "args": [MATH_SERVER_PATH],
    },
    "expense": {
        "transport": "streamable_http",  # if this fails, try "sse"
        "url": "https://splendid-gold-dingo.fastmcp.app/mcp",
    },
    "DSA-tracker": {
        "transport": "streamable_http",  # if this fails, try "sse"
        "url": "https://convinced-cyan-harrier.fastmcp.app/mcp",
    },
    "manim-server": {
        "transport": "stdio",
        "command": r"C:\Users\sujal\manim-mcp-server\.venv\Scripts\python.exe",
        "args": [r"C:\Users\sujal\manim-mcp-server\src\manim_server.py"],
        "env": {
            "MANIM_EXECUTABLE": r"C:\Users\sujal\manim-mcp-server\.venv\Scripts\manim.exe",
        },
    },
}

SYSTEM_PROMPT = (
    "You have access to tools across multiple MCP servers (math, expense tracker, and DSA tracker). "
    "When you choose to call a tool, do not narrate status updates. "
    "After tools run, return only a concise final answer."
)


def create_llm() -> ChatGoogleGenerativeAI:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        st.error(
            "Missing `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) in `.env`. "
            "Please set it and restart the app."
        )
        st.stop()
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    return ChatGoogleGenerativeAI(model=model, google_api_key=api_key)


async def load_mcp_tools(servers: dict):
    """Connect to each MCP server independently so one offline server doesn't break the app."""
    all_tools = []
    status = {}
    for name, config in servers.items():
        try:
            client = MultiServerMCPClient({name: config})
            server_tools = await client.get_tools()
            all_tools.extend(server_tools)
            status[name] = {"ok": True, "tools": [t.name for t in server_tools]}
        except Exception as exc:
            status[name] = {"ok": False, "error": str(exc)}
    return all_tools, status


def extract_text(content) -> str:
    """Normalize Gemini / LangChain message content (string or list of blocks) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
        return "\n".join(parts)
    return str(content) if content is not None else ""


st.set_page_config(page_title="MCP Chat", page_icon="🧰", layout="centered")
st.title("🧰 MCP Chat")

# One-time initialization
if "initialized" not in st.session_state:
    st.session_state.llm = create_llm()

    with st.spinner("Connecting to MCP servers..."):
        tools, server_status = asyncio.run(load_mcp_tools(SERVERS))

    st.session_state.tools = tools
    st.session_state.server_status = server_status
    st.session_state.tool_by_name = {t.name: t for t in tools}
    st.session_state.llm_with_tools = (
        st.session_state.llm.bind_tools(tools) if tools else st.session_state.llm
    )
    st.session_state.history = [SystemMessage(content=SYSTEM_PROMPT)]
    st.session_state.initialized = True

# Sidebar showing connected MCP servers & tools
with st.sidebar:
    st.subheader("Connected MCP Servers")
    for srv_name, info in st.session_state.server_status.items():
        if info["ok"]:
            with st.expander(f"✅ {srv_name} ({len(info['tools'])} tools)", expanded=False):
                for tool_name in info["tools"]:
                    st.code(tool_name, language=None)
        else:
            with st.expander(f"⚠️ {srv_name} (unavailable)", expanded=False):
                st.caption(info["error"])

    if st.button("Reconnect Servers"):
        del st.session_state["initialized"]
        st.rerun()

    if st.button("Clear Chat"):
        st.session_state.history = [SystemMessage(content=SYSTEM_PROMPT)]
        st.rerun()

# Render chat history (skip system + tool messages; hide intermediate AI with tool_calls)
for msg in st.session_state.history:
    if isinstance(msg, HumanMessage):
        with st.chat_message("user"):
            st.markdown(extract_text(msg.content))
    elif isinstance(msg, AIMessage):
        if getattr(msg, "tool_calls", None):
            continue
        with st.chat_message("assistant"):
            st.markdown(extract_text(msg.content))

# Chat input
user_text = st.chat_input("Type a message…")
if user_text:
    with st.chat_message("user"):
        st.markdown(user_text)
    st.session_state.history.append(HumanMessage(content=user_text))

    # First pass: let the model decide whether to call tools
    first = asyncio.run(st.session_state.llm_with_tools.ainvoke(st.session_state.history))
    tool_calls = getattr(first, "tool_calls", None)

    if not tool_calls:
        reply_text = extract_text(first.content)
        with st.chat_message("assistant"):
            st.markdown(reply_text)
        st.session_state.history.append(AIMessage(content=reply_text))
    else:
        # 1) Append assistant message WITH tool_calls (do NOT render)
        st.session_state.history.append(first)

        # 2) Execute requested tools (supports multi-step tool loops cleanly)
        max_rounds = 5
        current_ai = first
        for _ in range(max_rounds):
            tcs = getattr(current_ai, "tool_calls", None)
            if not tcs:
                break

            tool_msgs = []
            for tc in tcs:
                name = tc["name"]
                args = tc.get("args") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except Exception:
                        pass
                tool = st.session_state.tool_by_name[name]
                res = asyncio.run(tool.ainvoke(args))
                tool_msgs.append(
                    ToolMessage(
                        tool_call_id=tc["id"],
                        content=res if isinstance(res, str) else json.dumps(res),
                    )
                )

            st.session_state.history.extend(tool_msgs)
            current_ai = asyncio.run(
                st.session_state.llm_with_tools.ainvoke(st.session_state.history)
            )
            if getattr(current_ai, "tool_calls", None):
                st.session_state.history.append(current_ai)
            else:
                break

        reply_text = extract_text(current_ai.content)
        with st.chat_message("assistant"):
            st.markdown(reply_text)
        st.session_state.history.append(AIMessage(content=reply_text))
