from ...schemas.agent import AgentState
import os
import json
from ...core.logging import logger
from ...services.llms import get_llm
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_classic.agents import create_react_agent

with open(os.path.join(os.path.dirname(__file__), "mcp_config.json"), "r") as f:
    MCP_SERVERS = json.load(f)


async def search_files(state: AgentState) -> dict:
    llm = get_llm()
    messages = state.messages[-1].content if state.messages else ""
    client = MultiServerMCPClient({"filesystem": MCP_SERVERS["filesystem"]})
    tools = await client.get_tools()
    agent = create_react_agent(llm, tools)
    response = agent.ainvoke([{"role": "user", "content": messages}])
    return {"answer": response.content, "tools_used": ["list_files"], "sources": []}