from ...core.logging import logger
from ...services.llms import get_llm
from ...core.config import settings

from fastmcp import FastMCP
from duckduckgo_search import DDGS
from tavily import TavilyClient


async def register_web_search_tool(mcp: FastMCP):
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
            tavily_client = TavilyClient(api_key=settings.TAVILY_API_KEY)
            tavily_results = tavily_client.search(query, limit=num_results)
            for result in tavily_results:
                results.append({
                    "title": result.get("title"),
                    "url": result.get("url"),
                    "snippet": result.get("description")
                })
            return results

        except Exception as e:
            logger.error(f"Error during Tavily search for query '{query}': {e}")
            try:
                with DDGS() as ddgs:
                    for result in ddgs.text(query, max_results=num_results):
                        results.append({
                            "title": result.get("title"),
                            "url": result.get("href"),
                            "snippet": result.get("body")
                        })
                return results
            except Exception as e:
                logger.error(f"Error during DuckDuckGo search for query '{query}': {e}")
                return []
            
            
if __name__ == "__main__":
    mcp = FastMCP('web_search')
    register_web_search_tool(mcp)
    mcp.run(transport="streamable-http", port=8003)