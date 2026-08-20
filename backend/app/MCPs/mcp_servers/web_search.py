from fastmcp import FastMCP
from duckduckgo_search import DDGS

from app.core.config import settings
from app.core.logging import logger


def register_web_search_tool(mcp: FastMCP) -> None:
    """
    Registers the web search tool with the given FastMCP instance.
    """
    @mcp.tool()
    def search_web(query: str, num_results: int = 5) -> list[dict]:
        """
        Search the web using DuckDuckGo or tavily and return a list of results.

        Args:
            query: The search query string.
            num_results: The number of search results to return (default is 5).

        Returns:
            A list of dictionaries containing the search results.
        """
        results = []
        try:
            if settings.tavily_api_key:
                from tavily import TavilyClient

                tavily_results = TavilyClient(api_key=settings.tavily_api_key).search(query, max_results=num_results).get("results", [])
                for result in tavily_results:
                    results.append({"title": result.get("title"), "url": result.get("url"), "snippet": result.get("content")})
                return results

            with DDGS() as ddgs:
                for result in ddgs.text(query, max_results=num_results):
                    results.append({
                        "title": result.get("title"),
                        "url": result.get("href"),
                        "snippet": result.get("body"),
                    })
            return results
        except Exception as exc:
            logger.error("Web search failed for '%s': %s", query, exc)
            return {"ok": False, "error": str(exc), "results": []}
            
            
if __name__ == "__main__":
    mcp = FastMCP('web_search')
    register_web_search_tool(mcp)
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8003)
