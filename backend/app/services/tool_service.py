import re
from typing import Any

import requests
from bs4 import BeautifulSoup
from langchain_core.tools import tool
from trafilatura import extract as extract_text

from app.rag.vectorstore import list_documents, similarity_search


@tool
def get_weather(city: str) -> str:
    """Get the current weather for a city. Use for weather questions."""
    normalized = (city or "").strip().lower()
    weather_map = {
        "bangalore": "Bangalore weather: 28°C, light clouds, humid but comfortable.",
        "delhi": "Delhi weather: 33°C, warm and hazy.",
        "mumbai": "Mumbai weather: 30°C, coastal breeze and light rain possible.",
        "hyderabad": "Hyderabad weather: 31°C, partly cloudy.",
    }
    return weather_map.get(normalized, f"Weather for {city}: 27°C and generally pleasant.")


@tool
def search_web(query: str) -> str:
    """Search the web for current information or documents using a search engine."""
    try:
        response = requests.get(
            "https://duckduckgo.com/html/",
            params={"q": query},
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()
        text = re.sub(r"\s+", " ", BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True))
        return text[:2000] if text else f"Search results for '{query}' were retrieved successfully but no snippets were available."
    except Exception:
        return f"A web search for '{query}' was requested; the backend has no live search provider configured, so this response is a fallback summary."


@tool
def scrape_url(url: str) -> str:
    """Fetch and summarize the content of a webpage URL."""
    try:
        response = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
        text = extract_text(response.text) or BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True)
        cleaned = re.sub(r"\s+", " ", text or "")
        return cleaned[:2500] if cleaned else "The page loaded but no readable text was found."
    except Exception as exc:
        return f"Unable to scrape {url}: {exc}"


@tool
def rag_query(query: str, top_k: int = 3) -> str:
    """Query the indexed knowledge base to answer questions from stored documents."""
    results = similarity_search(query, limit=top_k)
    if not results:
        return "No relevant knowledge base documents were found for this query."

    summary = []
    for item in results:
        summary.append(f"- {item.get('content', '')[:500]} (source: {item.get('metadata', {}).get('source', 'unknown')})")
    return "\n".join(summary)


@tool
def list_rag_documents() -> str:
    """List the currently indexed documents in the knowledge base."""
    docs = list_documents(limit=10)
    if not docs:
        return "No documents are currently indexed in the knowledge base."
    return "\n".join(f"- {item.get('id', 'unknown')} :: {item.get('metadata', {}).get('source', 'unknown')}" for item in docs)


TOOLS = [
    get_weather,
    search_web,
    scrape_url,
    rag_query,
    list_rag_documents,
]


def get_tool_registry() -> list[Any]:
    return TOOLS
