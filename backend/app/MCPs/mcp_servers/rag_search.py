from __future__ import annotations

import json

from fastmcp import FastMCP

from app.rag.retrieve import similarity_search


def register_rag_search_tool(mcp: FastMCP) -> None:
    @mcp.tool()
    def rag_search(query: str, top_k: int = 3) -> str:
        """
        Search indexed documents.

        Each result contains:
        - retrieved content
        - document filename
        - page number / page label
        - related PDF images
        - image IDs and API URLs
        """
        results = similarity_search(
            query,
            limit=max(1, min(top_k, 10)),
        )

        return json.dumps(
            {
                "query": query,
                "results": results,
            },
            ensure_ascii=False,
        )


if __name__ == "__main__":
    server = FastMCP("rag")
    register_rag_search_tool(server)
    server.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8004,
    )