from ...core.logging import logger
from ...services.llms import get_llm
from ...core.config import settings

from fastmcp import FastMCP

def register_file_search_tool(mcp: FastMCP):
    """
    Registers the file search tool with the given FastMCP instance.
    """
    @mcp.tool
    async def list_files(directory: str) -> list[str]:
        """
        Lists all files in the specified directory.
        """
        import os
        try:
            files = os.listdir(directory)
            return [f for f in files if os.path.isfile(os.path.join(directory, f))]
        except Exception as e:
            logger.error(f"Error listing files in directory {directory}: {e}")
            return []
        
    @mcp.tool
    async def read_file(file_path: str) -> str:
        """
        Reads the content of the specified file.
        """
        try:
            with open(file_path, 'r') as file:
                return file.read()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return ""
        
    @mcp.tool
    async def new_file(file_path: str, content: str) -> str:
        """
        Creates a new file with the specified content.
        """
        try:
            with open(file_path, 'w') as file:
                file.write(content)
            return f"File {file_path} created successfully."
        except Exception as e:
            logger.error(f"Error creating file {file_path}: {e}")
            return f"Error creating file {file_path}: {e}"
        
if __name__ == "__main__":
    mcp = FastMCP('file_search')
    register_file_search_tool(mcp)
    mcp.run(transport="streamable-http", port=8001)