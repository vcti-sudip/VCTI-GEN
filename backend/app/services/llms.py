from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_openrouter import ChatOpenRouter
from langchain_ollama import ChatOllama


from app.core.config import settings
from app.core.logging import logger


def get_groq_llm(model_name: str | None = None, api_key: str | None = None) -> ChatGroq:
    model = model_name or settings.groq_model
    if model == "llama-3.1-70b-versatile":
        model = "openai/gpt-oss-120b"
    return ChatGroq(model=model, api_key=api_key or settings.groq_api_key)


def get_openrouter_llm(model_name: str | None = None, api_key: str | None = None) -> ChatOpenRouter:
    return ChatOpenRouter(model=model_name or settings.openrouter_model, api_key=api_key or settings.openrouter_api_key)


def get_ollama_llm(model_name: str | None = None, base_url: str | None = None) -> ChatOllama:
    return ChatOllama(model=model_name or settings.ollama_model, base_url=settings.ollama_base_url or base_url)


def get_google_genai_llm(model_name: str | None = None, api_key: str | None = None) -> ChatGoogleGenerativeAI:
    model = model_name or settings.gemini_model
    if model == "gemini-2.5-flash":
        model = "gemini-3.6-flash"
    return ChatGoogleGenerativeAI(model=model, google_api_key=api_key or settings.google_api_key)


def get_llm_candidates() -> list[tuple[str, BaseChatModel]]:
    """Return configured providers in response-generation priority order."""
    candidates: list[tuple[str, BaseChatModel]] = []
    if settings.openrouter_api_key:
        candidates.append(("OpenRouter", get_openrouter_llm()))
    if settings.groq_api_key:
        candidates.append(("Groq", get_groq_llm()))
    if settings.google_api_key:
        candidates.append(("Google Gemini", get_google_genai_llm()))
    if settings.ollama_base_url:
        candidates.append(("Ollama", get_ollama_llm()))
    return candidates


def has_llm_credentials() -> bool:
    return bool(get_llm_candidates())


def get_llm() -> BaseChatModel | None:
    """Compatibility helper that returns the preferred (OpenRouter) provider."""
    candidates = get_llm_candidates()
    return candidates[0][1] if candidates else None


def invoke_with_fallback(messages: Sequence[BaseMessage]) -> Any:
    """Synchronously call OpenRouter, then Groq, then Gemini on provider failure."""
    errors: list[str] = []
    for provider, llm in get_llm_candidates():
        try:
            logger.info("Generating response with %s", provider)
            return llm.invoke(messages)
        except Exception as exc:
            errors.append(f"{provider}: {exc}")
            logger.warning("%s response failed; trying the next provider: %s", provider, exc)
    raise RuntimeError("All LLM providers failed. " + " | ".join(errors))


async def ainvoke_react_with_fallback(tools: list[Any], messages: list[BaseMessage], prompt: str) -> dict[str, Any]:
    """Run tool calling with OpenRouter first and provider fallbacks on errors."""
    from langgraph.prebuilt import create_react_agent

    errors: list[str] = []
    for provider, llm in get_llm_candidates():
        try:
            logger.info("Running ReAct response with %s", provider)
            agent = create_react_agent(llm, tools, prompt=prompt)
            return await agent.ainvoke({"messages": messages})
        except Exception as exc:
            errors.append(f"{provider}: {exc}")
            logger.warning("%s ReAct response failed; trying the next provider: %s", provider, exc)
    raise RuntimeError("All LLM providers failed. " + " | ".join(errors))
