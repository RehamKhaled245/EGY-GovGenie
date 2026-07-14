"""
Embedding Model — converts text into vectors for the vector store.

Two options:
  - OpenAI  : best quality, costs money per token
  - Local   : multilingual sentence-transformers model, free, runs on CPU,
              supports Arabic + English (needed for our AR/EN service data)

Usage:
    from govgenie.core.embeddings import get_embeddings
    embeddings = get_embeddings()
"""
from langchain_core.embeddings import Embeddings
from govgenie.config.settings import settings


def get_embeddings() -> Embeddings:
    """
    Returns embedding model based on settings.llm_provider.
    OpenAI provider → OpenAI embeddings.
    Gemini/Ollama   → free local multilingual sentence-transformers model.
    """
    provider = settings.llm_provider.lower()

    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
        )
    else:
        # Free local model — no API key needed
        # Multilingual (50+ languages incl. Arabic) — all-MiniLM-L6-v2 is
        # English-only and gives poor results on our Arabic/English service data.
        # Downloads ~470MB on first run, then cached.
        from langchain_huggingface import HuggingFaceEmbeddings
        return HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            model_kwargs={"device": "cpu"},
        )