
from venv import logger

from schemas.agent import AgentState
from .prompts import ROUTING_PROMPT
from ..services.llms import get_llm, has_llm_credentials
from ..core.logging import logger
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

def route_query(state: AgentState) -> dict:
    query = state.messages[-1].content if state.messages else ""
    llm = get_llm()

    logger.info("Routing query: %s", query)
    messages = [SystemMessage(content=ROUTING_PROMPT.format(query=query))]
    try:
        response = llm.invoke(messages)
        decision = response.content.strip().lower()
        logger.info("Routing decision: %s", decision)
        if decision == "yes":
            return {"route": "tools"}
        else:
            return {"route": "direct"}
    except Exception as exc: 
        logger.exception("Routing failed: %s", exc)
        return {"route": "direct"}