from app.core.config import settings
from app.llm.base import BaseLLM
from app.llm.gemini import GeminiLLM
from app.llm.openai import OpenAILLM
from app.llm.groq import GroqLLM
from app.llm.mock import MockLLM


class LLMFactory:

    @staticmethod
    def create(agent_name: str | None = None) -> BaseLLM:
        provider = settings.LLM_PROVIDER.strip().lower()

        if provider == "mock":
            return MockLLM()

        if provider == "gemini":
            return GeminiLLM()

        if provider == "openai":
            return OpenAILLM()

        if provider == "groq":
            return GroqLLM(agent_name=agent_name)

        raise ValueError(
            f"Unsupported LLM provider: '{settings.LLM_PROVIDER}'. "
            f"Supported: gemini, openai, groq, mock"
        )
