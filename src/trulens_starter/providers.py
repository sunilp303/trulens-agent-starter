"""Provider factory: pick the chat LLM + matching TruLens feedback provider."""

from __future__ import annotations

from typing import Any

DEFAULT_MODELS = {
    "openai": ("gpt-4o-mini", "gpt-4o"),
    "litellm": ("anthropic/claude-haiku-4-5-20251001", "anthropic/claude-sonnet-4-6"),
    "bedrock": ("anthropic.claude-3-haiku-20240307-v1:0", "anthropic.claude-3-sonnet-20240229-v1:0"),
    "cortex": ("mistral-large", "mistral-large"),
    "google": ("gemini-1.5-flash", "gemini-1.5-pro"),
    "ollama": ("llama3.1", "llama3.1"),
}


def get_providers(
    name: str, chat_model: str | None = None, judge_model: str | None = None
) -> tuple[Any, Any]:
    """Return (chat_llm, trulens_feedback_provider) for the named provider.

    Imports are local so installing one provider extra doesn't require the others.
    """
    name = name.lower()
    chat_default, judge_default = DEFAULT_MODELS.get(name, (None, None))
    chat_model = chat_model or chat_default
    judge_model = judge_model or judge_default

    if name == "openai":
        from langchain_openai import ChatOpenAI
        from trulens.providers.openai import OpenAI as TruOpenAI

        return ChatOpenAI(model=chat_model), TruOpenAI(model_engine=judge_model)

    if name == "litellm":
        from langchain_litellm import ChatLiteLLM
        from trulens.providers.litellm import LiteLLM as TruLiteLLM

        return ChatLiteLLM(model=chat_model), TruLiteLLM(model_engine=judge_model)

    if name == "bedrock":
        from langchain_aws import ChatBedrock
        from trulens.providers.bedrock import Bedrock as TruBedrock

        return ChatBedrock(model_id=chat_model), TruBedrock(model_id=judge_model)

    if name == "cortex":
        from langchain_snowflake import ChatSnowflakeCortex
        from trulens.providers.cortex import Cortex as TruCortex

        return ChatSnowflakeCortex(model=chat_model), TruCortex(model_engine=judge_model)

    if name == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        from trulens.providers.google import Google as TruGoogle

        return (
            ChatGoogleGenerativeAI(model=chat_model),
            TruGoogle(model_engine=judge_model),
        )

    if name == "ollama":
        from langchain_ollama import ChatOllama
        from trulens.providers.huggingface import Huggingface as TruHF

        return ChatOllama(model=chat_model), TruHF()

    raise ValueError(
        f"Unknown TRULENS_PROVIDER={name!r}. "
        "Expected one of: openai, litellm, bedrock, cortex, google, ollama."
    )
