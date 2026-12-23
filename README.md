# MCP Chatbot

A multi-server MCP client and Streamlit chatbot powered by **Google Gemini** (`ChatGoogleGenerativeAI`), connecting to local and remote Model Context Protocol (MCP) servers including a local **FastMCP Math Server**, remote **Expense Tracker**, remote **DSA-tracker**, and local **Manim** animation server.

## Project Structure

- `math_server.py` — Local FastMCP stdio server providing `add`, `subtract`, `multiply`, `divide`, `power`, and `modulo`.
- `client1.py` — CLI multi-server MCP client (`MultiServerMCPClient`) that connects to all configured servers, binds their tools to Gemini, executes tool calls, and returns the final answer.
- `app.py` — Streamlit chat UI (`MCP Chat`) with sidebar server/tool status, chat history, multi-step tool calling, and reconnect/clear buttons.
- `.env` / `.env.example` — Gemini API key and model configuration.

## Configured MCP Servers

| Name | Transport | Target |
| --- | --- | --- |
| `math` | `stdio` | Local `math_server.py` |
| `expense` | `streamable_http` | `https://splendid-gold-dingo.fastmcp.app/mcp` |
| `DSA-tracker` | `streamable_http` | `https://convinced-cyan-harrier.fastmcp.app/mcp` |
| `manim-server` | `stdio` | Local `manim-mcp-server` (`C:\Users\sujal\manim-mcp-server\src\manim_server.py`) |

## Quick Start

Activate the virtual environment and run either the CLI client or the Streamlit app:

```powershell
# CLI client
.venv\Scripts\python.exe client1.py "What is 23 multiplied by 47? Use the math tool."

# Streamlit UI
.venv\Scripts\streamlit.exe run app.py
```
