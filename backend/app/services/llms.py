from __future__ import annotations

from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_groq import ChatGroq
from langchain_openrouter import ChatOpenRouter

from app.core.config import settings
from app.core.logging import logger


def get_groq_llm(model_name: str | None = None, api_key: str | None = None) -> ChatGroq:
    return ChatGroq(model=model_name or settings.groq_model, api_key=api_key or settings.groq_api_key)


def get_openrouter_llm(model_name: str | None = None, api_key: str | None = None) -> ChatOpenRouter:
    return ChatOpenRouter(model=model_name or settings.openrouter_model, api_key=api_key or settings.openrouter_api_key)


def has_llm_credentials() -> bool:
    return bool(settings.groq_api_key or settings.openrouter_api_key)


def get_llm() -> BaseChatModel | None:
    if settings.llm_provider.lower() == "groq" and settings.groq_api_key:
        logger.info("Using Groq LLM")
        return get_groq_llm()
    if settings.llm_provider.lower() == "openrouter" and settings.openrouter_api_key:
        logger.info("Using OpenRouter LLM")
        return get_openrouter_llm()

    if settings.groq_api_key:
        logger.info("Using Groq LLM")
        return get_groq_llm()
    if settings.openrouter_api_key:
        logger.info("Using OpenRouter LLM")
        return get_openrouter_llm()

    logger.warning("No valid LLM credentials found.")
    return None
