"""CLI MCP client connecting to multiple local and remote MCP servers using Gemini."""

import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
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
    "You have access to MCP tools across multiple servers (math, expense tracker, and DSA tracker). "
    "Use the appropriate tool(s) when helpful, and return a clear, concise final answer."
)


def create_llm() -> ChatGoogleGenerativeAI:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Missing GOOGLE_API_KEY (or GEMINI_API_KEY) in environment / .env file."
        )
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    return ChatGoogleGenerativeAI(model=model, google_api_key=api_key)


async def load_tools_from_servers(servers: dict):
    """Connect to each MCP server and gather tools, warning on any unreachable server."""
    all_tools = []
    for name, config in servers.items():
        try:
            client = MultiServerMCPClient({name: config})
            server_tools = await client.get_tools()
            all_tools.extend(server_tools)
            print(f"[OK] Connected to '{name}' ({len(server_tools)} tools)")
        except Exception as exc:
            print(f"[WARN] Could not connect to '{name}': {exc}")
    return all_tools


async def main() -> None:
    tools = await load_tools_from_servers(SERVERS)
    if not tools:
        print("No tools available from any MCP server.")
        return

    named_tools = {tool.name: tool for tool in tools}
    print("\nAvailable tools:", list(named_tools.keys()))

    llm = create_llm()
    llm_with_tools = llm.bind_tools(tools)

    prompt = (
        " ".join(sys.argv[1:])
        if len(sys.argv) > 1
        else "What is 23 multiplied by 47? Use the math tool."
    )
    print(f"\nPrompt: {prompt}")

    messages = [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)]
    response = await llm_with_tools.ainvoke(messages)

    if not getattr(response, "tool_calls", None):
        print("\nLLM Reply:", response.content)
        return

    messages.append(response)
    for tc in response.tool_calls:
        selected_tool = tc["name"]
        selected_tool_args = tc.get("args") or {}
        selected_tool_id = tc["id"]

        print(f"Calling tool '{selected_tool}' with args: {selected_tool_args}")
        result = await named_tools[selected_tool].ainvoke(selected_tool_args)
        messages.append(
            ToolMessage(
                tool_call_id=selected_tool_id,
                content=result if isinstance(result, str) else json.dumps(result),
            )
        )

    final_response = await llm_with_tools.ainvoke(messages)
    content = final_response.content
    if isinstance(content, list):
        content = "\n".join(
            item["text"] if isinstance(item, dict) and "text" in item else str(item)
            for item in content
        )
    print(f"\nFinal response: {content}")


if __name__ == "__main__":
    asyncio.run(main())
