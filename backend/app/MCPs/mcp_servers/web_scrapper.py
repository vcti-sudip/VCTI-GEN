from __future__ import annotations

import json
import re
from urllib.parse import urlparse

import requests
import trafilatura
from bs4 import BeautifulSoup
from fastmcp import FastMCP


def register_web_scraper_tool(mcp: FastMCP) -> None:
    @mcp.tool()
    def scrape_url(url: str, max_chars: int = 5000) -> str:
        """Fetch a valid HTTP(S) page and return cleaned main text and metadata."""
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return json.dumps({"ok": False, "url": url, "error": "A valid HTTP(S) URL is required."})
        try:
            response = requests.get(url, timeout=15, headers={"User-Agent": "VCTI-Agent/1.0"})
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            title = soup.title.get_text(" ", strip=True) if soup.title else ""
            content = trafilatura.extract(response.text) or soup.get_text(" ", strip=True)
            content = re.sub(r"\s+", " ", content or "").strip()
            return json.dumps({"ok": True, "url": url, "title": title, "content": content[:max_chars], "status_code": response.status_code}, ensure_ascii=True)
        except requests.RequestException as exc:
            return json.dumps({"ok": False, "url": url, "error": f"Request failed: {exc}"})
        except Exception as exc:
            return json.dumps({"ok": False, "url": url, "error": str(exc)})


if __name__ == "__main__":
    server = FastMCP("web_scraper")
    register_web_scraper_tool(server)
    server.run(transport="streamable-http", host="0.0.0.0", port=8005)
