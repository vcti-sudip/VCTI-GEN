# VCTI Agent Backend

This backend implements a modular LangGraph ReAct agent with FastAPI, MCP servers, and Qdrant-backed RAG. APIs call graph functions, the agent chooses tools through LangChain tool calling, and each MCP server owns one external capability.

## Architecture

- API layer: FastAPI routes under `app/apis/routes`
- Agent layer: LangGraph graph in `app/agents/graph.py`
- Tools: tool implementations in `app/services/tool_service.py`
- RAG: Qdrant-backed vector store in `app/rag/vectorstore.py`
- MCP servers: `app/MCPs/mcp_servers` (filesystem, weather, search, RAG, scraper)
- MCP clients: `app/MCPs/mcp_clients` (one adapter per server plus a registry)
- Data: PostgreSQL helpers in `app/databases`
- Configuration: `app/core/config.py`

## Local startup

1. Create a virtual environment.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill your credentials.
4. Start the app:
   `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

## Start MCP servers

Run each command from the backend directory in a separate terminal:

`python -m app.MCPs.mcp_servers.file_search`

`python -m app.MCPs.mcp_servers.weather_search`

`python -m app.MCPs.mcp_servers.web_search`

`python -m app.MCPs.mcp_servers.rag_search`

`python -m app.MCPs.mcp_servers.web_scrapper`

The client registry in `app/MCPs/mcp_clients/registry.py` is ready for remote tool loading. The graph also keeps local equivalents so an unavailable MCP server does not crash the API.

## Endpoints

- `GET /api/health`
- `POST /api/chat`
- `POST /api/rag/ingest`
- `POST /api/rag/query`

## Example chat requests

- "What is the weather in Bangalore?"
- "Search the web for the latest LangGraph release."
- "According to our documents, what is the leave policy?"
- "Scrape this URL and summarize it."
- "Search for the official LangGraph release page and then scrape that page."
- "List PDFs in the knowledge base and answer my question using the indexed documents."

## Notes

- Tool routing is LLM-driven via a LangGraph ReAct loop rather than a large intent router.
- The graph supports repeated and multi-tool calls, direct conversational responses, and failure-safe fallback behavior.
- Filesystem access is restricted to `ALLOWED_FILESYSTEM_ROOT`.
