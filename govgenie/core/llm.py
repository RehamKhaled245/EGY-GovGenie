"""
LLM Client — single place to swap between OpenAI, Gemini, and Ollama.
Every agent imports get_llm() from here. Nobody else calls the LLM directly.

Usage:
    from govgenie.core.llm import get_llm
    llm = get_llm()
    response = llm.invoke("your prompt")
"""
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from langchain_core.language_models import BaseChatModel
from govgenie.config.settings import settings


def get_llm(temperature: float = 0.3) -> BaseChatModel:
    """
    Returns the configured LLM client based on settings.llm_provider.

    temperature=0.3 is a good default for government guidance:
    low enough to be consistent, not so low it sounds robotic.
    """
    provider = settings.llm_provider.lower()

    if provider == "openai":
        return ChatOpenAI(
            model=settings.llm_model,
            temperature=temperature,
            api_key=settings.openai_api_key,
        )

    elif provider == "gemini":
        # Gemini uses the same OpenAI-compatible interface via langchain
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.llm_model,
            temperature=temperature,
            google_api_key=settings.google_api_key,
        )

    elif provider == "ollama":
        # Free local option — run: ollama pull llama3.2
        return ChatOllama(
            model=settings.llm_model,
            temperature=temperature,
        )

    else:
        raise ValueError(
            f"Unknown LLM provider: '{provider}'. "
            f"Set LLM_PROVIDER to 'openai', 'gemini', or 'ollama' in your .env"
        )
def extract_text(response) -> str:
    """
    Safely extract plain text from an LLM response.

    Some providers (notably recent Gemini models) return `response.content`
    as a list of content blocks (e.g. [{"type": "text", "text": "...", "extras": {...}}])
    instead of a plain string. This function normalizes both cases into
    clean text so it can be shown directly in the UI.
    """
    content = response.content

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text" and "text" in block:
                    parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts).strip()

    return str(content)