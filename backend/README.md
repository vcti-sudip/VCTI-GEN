# VCTI Agent Backend

This backend implements a modular LangGraph agent with FastAPI, RAG, and tool orchestration. The code is intentionally functional and simple: APIs call graph functions, the graph chooses tools through LangChain tool calling, and services stay focused on one responsibility.

## Architecture

- API layer: FastAPI routes under `app/apis/routes`
- Agent layer: LangGraph graph in `app/agents/graph.py`
- Tools: tool implementations in `app/services/tool_service.py`
- RAG: Chroma-backed vector store in `app/rag/vectorstore.py`
- Data: PostgreSQL helpers in `app/databases`
- Configuration: `app/core/config.py`

## Local startup

1. Create a virtual environment.
2. Install dependencies:
   `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill your credentials.
4. Start the app:
   `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

## Endpoints

- `GET /api/health`
- `POST /api/chat`
- `POST /api/rag/ingest`

## Example chat requests

- "What is the weather in Bangalore?"
- "Search the web for the latest LangGraph release."
- "According to our documents, what is the leave policy?"
- "Scrape this URL and summarize it."
- "Search for the official LangGraph release page and then scrape that page."
- "List PDFs in the knowledge base and answer my question using the indexed documents."

## Notes

- MCP is intentionally left out of this phase.
- Tool routing is LLM-driven via LangGraph tool-calling rather than a hardcoded manual router.
- The graph supports repeated tool use and failure-safe fallback behavior.
