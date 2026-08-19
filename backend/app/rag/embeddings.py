from functools import lru_cache
from logging import config

from langchain_huggingface import HuggingFaceEmbeddings
from core.config import settings


@lru_cache(maxsize=1)
def get_embedding():
    return HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL,
        encode_kwargs={
            "normalize_embeddings": True,
        },
    )
