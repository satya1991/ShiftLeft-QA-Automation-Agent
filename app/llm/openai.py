from typing import Any
import logging

from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.llm.base import BaseLLM

logger = logging.getLogger(__name__)


class OpenAILLM(BaseLLM):

    def __init__(self) -> None:
        self._client = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0,
        )

    @property
    def provider_name(self) -> str:
        return "OpenAI"

    def invoke(self, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        self._log_request()
        messages = self._build_messages(system_prompt=system_prompt, user_prompt=user_prompt)

        try:
            response = self._client.invoke(messages)
            self._validate_response(response)
            self._log_response()
            return self._parse_json(response.content)
        except Exception:
            logger.exception("%s invocation failed.", self.provider_name)
            raise
