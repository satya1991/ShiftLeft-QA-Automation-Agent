from typing import Any
import logging

from langchain_groq import ChatGroq

from app.core.config import settings
from app.llm.base import BaseLLM

logger = logging.getLogger(__name__)

# One dedicated Groq key per agent (pipeline order).
_AGENT_KEY_ATTR: dict[str, str] = {
    "ContextAgent": "GROQ_API_KEY_CONTEXT",
    "ContractAgent": "GROQ_API_KEY_CONTRACT",
    "QATestArchitectAgent": "GROQ_API_KEY_QA_TEST_ARCHITECT",
    "DeveloperGuidelineAgent": "GROQ_API_KEY_DEVELOPER_GUIDELINE",
    "AutomationCodingAgent": "GROQ_API_KEY_AUTOMATION_CODING",
    "FailureAnalysisAgent": "GROQ_API_KEY_FAILURE_ANALYSIS",
}

_ALL_KEY_ATTRS = (
    "GROQ_API_KEY_CONTEXT",
    "GROQ_API_KEY_CONTRACT",
    "GROQ_API_KEY_QA_TEST_ARCHITECT",
    "GROQ_API_KEY_DEVELOPER_GUIDELINE",
    "GROQ_API_KEY_AUTOMATION_CODING",
    "GROQ_API_KEY_FAILURE_ANALYSIS",
    # Legacy fallbacks
    "GROQ_API_KEY",
    "GROQ_API_KEY_2",
)


def _key_from_attr(attr: str) -> str:
    return (getattr(settings, attr, "") or "").strip()


def _pool_keys() -> list[str]:
    raw = (getattr(settings, "GROQ_API_KEY_POOL", "") or "").strip()
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def _all_configured_keys() -> list[str]:
    seen: set[str] = set()
    keys: list[str] = []
    for attr in _ALL_KEY_ATTRS:
        key = _key_from_attr(attr)
        if key and key not in seen:
            seen.add(key)
            keys.append(key)
    for key in _pool_keys():
        if key and key not in seen:
            seen.add(key)
            keys.append(key)
    return keys


def resolve_groq_api_key(agent_name: str | None = None) -> str:
    attr = _AGENT_KEY_ATTR.get(agent_name or "")
    if attr:
        key = _key_from_attr(attr)
        if key:
            return key

    keys = _all_configured_keys()
    if not keys:
        raise ValueError(
            "No Groq API keys configured. Set GROQ_API_KEY_CONTEXT … "
            "GROQ_API_KEY_FAILURE_ANALYSIS (or legacy GROQ_API_KEY)."
        )
    return keys[0]


def _is_rate_limit_error(exc: BaseException) -> bool:
    name = type(exc).__name__.lower()
    text = str(exc).lower()
    return (
        "ratelimit" in name
        or "rate_limit" in text
        or "rate limit" in text
        or "tokens per day" in text
        or "tpd" in text
        or "429" in text
    )


class GroqLLM(BaseLLM):

    # Keep requests under free-tier TPM/TPD when context artifacts are large.
    _MAX_USER_CHARS = 6000
    _MAX_SYSTEM_CHARS = 3500

    def __init__(self, agent_name: str | None = None, api_key: str | None = None) -> None:
        self._agent_name = agent_name or "default"
        self._api_key = api_key or resolve_groq_api_key(agent_name)
        self._tried_keys: set[str] = {self._api_key}
        self._model = settings.GROQ_MODEL
        # openai/gpt-oss-* often fails with forced JSON mode on Groq.
        self._use_json_mode = "gpt-oss" not in self._model.lower()
        self._client = self._build_client(self._api_key)
        logger.info(
            "GroqLLM agent=%s key=...%s model=%s",
            self._agent_name,
            self._api_key[-6:],
            self._model,
        )

    def _build_client(self, api_key: str) -> ChatGroq:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "api_key": api_key,
            "temperature": 0,
            # Prefer enough room for structured artifacts; gpt-oss needs more
            # without json_object mode because it tends to truncate mid-JSON.
            "max_tokens": 6000 if not self._use_json_mode else 4000,
        }
        if self._use_json_mode:
            kwargs["model_kwargs"] = {"response_format": {"type": "json_object"}}
        return ChatGroq(**kwargs)

    def _failover_client(self) -> bool:
        for alt in _all_configured_keys():
            if alt in self._tried_keys:
                continue
            logger.warning(
                "%s rate-limited on key=...%s — failing over to key=...%s",
                self.provider_name,
                self._api_key[-6:],
                alt[-6:],
            )
            self._api_key = alt
            self._tried_keys.add(alt)
            self._client = self._build_client(alt)
            return True
        return False

    @property
    def provider_name(self) -> str:
        return f"Groq[{self._agent_name}]"

    @staticmethod
    def _truncate(text: str, limit: int) -> str:
        if len(text) <= limit:
            return text
        return text[:limit] + "\n...[truncated for token budget]..."

    def _invoke_once(self, messages: list[Any]) -> Any:
        return self._client.invoke(messages)

    def _invoke_with_failover(self, messages: list[Any]) -> Any:
        while True:
            try:
                return self._invoke_once(messages)
            except Exception as exc:
                if _is_rate_limit_error(exc) and self._failover_client():
                    continue
                raise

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
            response = self._invoke_with_failover(messages)
            self._validate_response(response)
            content = self._normalize_content(getattr(response, "content", ""))
            if not content.strip():
                raise ValueError(f"{self.provider_name} returned invalid JSON.")
            self._log_response()
            return self._parse_json(content)
        except ValueError as exc:
            if "invalid JSON" not in str(exc).lower():
                raise
            logger.warning(
                "%s returned invalid JSON, retrying with compact schema instruction",
                self.provider_name,
            )
            retry_system = (
                strict_system
                + "\nCRITICAL RETRY: Minify the JSON. Escape all quotes and newlines inside string values. "
                "Do not include markdown or commentary."
            )
            retry_messages = self._build_messages(
                system_prompt=retry_system, user_prompt=user_prompt
            )
            response = self._invoke_with_failover(retry_messages)
            self._validate_response(response)
            content = self._normalize_content(getattr(response, "content", ""))
            self._log_response()
            return self._parse_json(content)
        except Exception:
            logger.exception("%s invocation failed.", self.provider_name)
            raise
