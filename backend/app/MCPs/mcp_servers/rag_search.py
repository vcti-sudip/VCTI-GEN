from __future__ import annotations

import json

from fastmcp import FastMCP

from app.rag.vectorstore import list_documents, similarity_search


def register_rag_search_tool(mcp: FastMCP) -> None:
    @mcp.tool()
    def rag_search(query: str, top_k: int = 3) -> str:
        """Search indexed documents and return source-backed chunks."""
        results = similarity_search(query, limit=max(1, min(top_k, 10)))
        return json.dumps({"query": query, "results": results}, ensure_ascii=True)

    @mcp.tool()
    def list_indexed_documents(limit: int = 20) -> str:
        """List documents currently indexed in the knowledge base."""
        return json.dumps({"documents": list_documents(limit=limit)}, ensure_ascii=True)


if __name__ == "__main__":
    server = FastMCP("rag")
    register_rag_search_tool(server)
    server.run(transport="streamable-http", host="0.0.0.0", port=8004)
