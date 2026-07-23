from typing import Any
import logging

from langchain_groq import ChatGroq

from app.core.config import settings
from app.llm.base import BaseLLM

logger = logging.getLogger(__name__)

# Agent → key slot (1 or 2) so token spend is split across Groq accounts.
# Slot 1: early pipeline (ingest + design)
# Slot 2: later pipeline (dev guidance + automation + failure)
_AGENT_KEY_SLOT: dict[str, int] = {
    "ContextAgent": 1,
    "ContractAgent": 1,
    "QATestArchitectAgent": 1,
    "DeveloperGuidelineAgent": 2,
    "AutomationCodingAgent": 2,
    "FailureAnalysisAgent": 2,
}


def resolve_groq_api_key(agent_name: str | None = None) -> str:
    key1 = (settings.GROQ_API_KEY or "").strip()
    key2 = (settings.GROQ_API_KEY_2 or "").strip()

    if not key1 and not key2:
        raise ValueError("No Groq API keys configured (GROQ_API_KEY / GROQ_API_KEY_2).")

    slot = _AGENT_KEY_SLOT.get(agent_name or "", 1)
    if slot == 2 and key2:
        return key2
    if key1:
        return key1
    return key2


class GroqLLM(BaseLLM):

    # Keep requests under free-tier TPM/TPD when context artifacts are large.
    _MAX_USER_CHARS = 6000
    _MAX_SYSTEM_CHARS = 3500

    def __init__(self, agent_name: str | None = None, api_key: str | None = None) -> None:
        self._agent_name = agent_name or "default"
        self._api_key = api_key or resolve_groq_api_key(agent_name)
        self._model = settings.GROQ_MODEL
        # openai/gpt-oss-* often fails with forced JSON mode on Groq.
        self._use_json_mode = "gpt-oss" not in self._model.lower()
        kwargs: dict[str, Any] = {
            "model": self._model,
            "api_key": self._api_key,
            "temperature": 0,
            "max_tokens": 4000 if not self._use_json_mode else 2500,
        }
        if self._use_json_mode:
            kwargs["model_kwargs"] = {"response_format": {"type": "json_object"}}
        self._client = ChatGroq(**kwargs)
        logger.info(
            "GroqLLM agent=%s key=...%s model=%s",
            self._agent_name,
            self._api_key[-6:],
            self._model,
        )

    @property
    def provider_name(self) -> str:
        return f"Groq[{self._agent_name}]"

    @staticmethod
    def _truncate(text: str, limit: int) -> str:
        if len(text) <= limit:
            return text
        return text[:limit] + "\n...[truncated for token budget]..."

    def invoke(self, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        self._log_request()
        system_prompt = self._truncate(system_prompt, self._MAX_SYSTEM_CHARS)
        user_prompt = self._truncate(user_prompt, self._MAX_USER_CHARS)
        strict_system = (
            system_prompt
            + "\n\nOUTPUT FORMAT: Return a single valid JSON object only. "
            "Any code values MUST be JSON strings with escaped newlines (\\n), never raw line breaks."
        )
        messages = self._build_messages(system_prompt=strict_system, user_prompt=user_prompt)

        try:
            response = self._client.invoke(messages)
            self._validate_response(response)
            content = self._normalize_content(getattr(response, "content", ""))
            if not content.strip():
                raise ValueError(f"{self.provider_name} returned invalid JSON.")
            self._log_response()
            return self._parse_json(content)
        except ValueError as exc:
            if "invalid JSON" not in str(exc).lower():
                raise
            logger.warning("%s returned invalid JSON, retrying with compact schema instruction", self.provider_name)
            retry_system = (
                strict_system
                + "\nCRITICAL RETRY: Minify the JSON. Escape all quotes and newlines inside string values. "
                "Do not include markdown or commentary."
            )
            retry_messages = self._build_messages(system_prompt=retry_system, user_prompt=user_prompt)
            response = self._client.invoke(retry_messages)
            self._validate_response(response)
            content = self._normalize_content(getattr(response, "content", ""))
            self._log_response()
            return self._parse_json(content)
        except Exception:
            logger.exception("%s invocation failed.", self.provider_name)
            raise
