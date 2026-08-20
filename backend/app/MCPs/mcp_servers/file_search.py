from __future__ import annotations

from pathlib import Path

from fastmcp import FastMCP

from app.core.config import settings
from app.core.logging import logger


def _safe_path(path: str) -> Path:
    root = Path(settings.allowed_filesystem_root).resolve()
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    candidate = candidate.resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("The requested path is outside the allowed filesystem root.")
    return candidate


def register_file_search_tool(mcp: FastMCP) -> None:
    @mcp.tool()
    def list_files(directory: str, recursive: bool = False, extension: str | None = None) -> dict:
        """List files and directories below the configured safe root."""
        try:
            path = _safe_path(directory)
            if not path.is_dir():
                return {"ok": False, "error": "Directory does not exist.", "items": []}
            entries = path.rglob("*") if recursive else path.iterdir()
            items = []
            for entry in sorted(entries):
                if extension and entry.is_file() and entry.suffix.lower() != extension.lower():
                    continue
                items.append({"name": str(entry.relative_to(path)), "type": "directory" if entry.is_dir() else "file", "size": entry.stat().st_size if entry.is_file() else None, "modified": entry.stat().st_mtime})
            return {"ok": True, "directory": str(path), "items": items}
        except Exception as exc:
            logger.warning("Filesystem tool failed: %s", exc)
            return {"ok": False, "error": str(exc), "items": []}

    @mcp.tool()
    def read_file(file_path: str) -> dict:
        """Read a UTF-8 text file below the configured safe root."""
        try:
            path = _safe_path(file_path)
            if not path.is_file():
                return {"ok": False, "error": "File does not exist.", "content": ""}
            return {"ok": True, "path": str(path), "content": path.read_text(encoding="utf-8")}
        except Exception as exc:
            return {"ok": False, "error": str(exc), "content": ""}


if __name__ == "__main__":
    server = FastMCP("filesystem")
    register_file_search_tool(server)
    # The API reaches this service over Docker's bridge network, so FastMCP
    # must listen on every container interface rather than only 127.0.0.1.
    server.run(transport="streamable-http", host="0.0.0.0", port=8001)
