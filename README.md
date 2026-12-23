# MCP Chatbot (CampusX Video Project + DSA-Tracker + Gemini)

Implementation of the **CampusX** tutorial *"How to build MCP Clients | MCP Trilogy"* (`https://youtu.be/o4ajsc-tSBc`), adapted to use **Google Gemini** (`ChatGoogleGenerativeAI`), a working local **FastMCP Math Server**, and the additional remote **DSA-tracker** MCP server.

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
| `manim-server` | `stdio` (optional, commented out) | Local `manim-mcp-server` if you install Manim |

## Quick Start

Activate the virtual environment and run either the CLI client or the Streamlit app:

```powershell
# CLI client
.venv\Scripts\python.exe client1.py "What is 23 multiplied by 47? Use the math tool."

# Streamlit UI
.venv\Scripts\streamlit.exe run app.py
```
