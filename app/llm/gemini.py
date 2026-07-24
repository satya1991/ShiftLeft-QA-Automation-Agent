from typing import Any
import logging
import time
import threading

from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings
from app.llm.base import BaseLLM

logger = logging.getLogger(__name__)

MAX_RETRIES = 5
RETRY_BACKOFF = [5, 15, 30, 45, 60]

_key_lock = threading.Lock()
_current_key_index = 0
_disabled_keys: set[str] = set()


def _get_api_keys() -> list[str]:
    keys = [
        k for k in [
            settings.GEMINI_API_KEY,
            settings.GEMINI_API_KEY_2,
            settings.GEMINI_API_KEY_3,
        ]
        if k and k not in _disabled_keys
    ]
    if not keys:
        raise ValueError("No usable Gemini API keys configured.")
    return keys


def _next_key() -> str:
    global _current_key_index
    keys = _get_api_keys()
    with _key_lock:
        key = keys[_current_key_index % len(keys)]
        _current_key_index = (_current_key_index + 1) % len(keys)
        return key


def _disable_key(api_key: str, reason: str) -> None:
    with _key_lock:
        _disabled_keys.add(api_key)
    logger.error("Disabled Gemini key ending ...%s (%s)", api_key[-6:], reason)


class GeminiLLM(BaseLLM):

    def __init__(self) -> None:
        self._api_key = _next_key()
        self._client = self._build_client(self._api_key)
        logger.info("GeminiLLM using key ending ...%s", self._api_key[-6:])

    def _build_client(self, api_key: str) -> ChatGoogleGenerativeAI:
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=api_key,
            temperature=0,
        )

    @property
    def provider_name(self) -> str:
        return "Gemini"

    def invoke(self, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        self._log_request()
        messages = self._build_messages(system_prompt=system_prompt, user_prompt=user_prompt)

        last_exc: Exception | None = None
        for attempt in range(MAX_RETRIES):
            try:
                response = self._client.invoke(messages)
                self._validate_response(response)
                self._log_response()
                return self._parse_json(response.content)
            except Exception as exc:
                last_exc = exc
                err_str = str(exc).lower()

                if "401" in err_str or "unauthenticated" in err_str:
                    _disable_key(self._api_key, "UNAUTHENTICATED")
                    try:
                        new_key = _next_key()
                    except ValueError:
                        logger.exception("%s invocation failed.", self.provider_name)
                        raise
                    self._api_key = new_key
                    self._client = self._build_client(new_key)
                    logger.warning(
                        "%s auth failed, switched to key ...%s",
                        self.provider_name,
                        new_key[-6:],
                    )
                    continue

                retryable = any(k in err_str for k in (
                    "503", "429", "unavailable", "overloaded",
                    "quota", "resource_exhausted",
                ))
                if retryable and attempt < MAX_RETRIES - 1:
                    new_key = _next_key()
                    self._api_key = new_key
                    self._client = self._build_client(new_key)
                    wait = RETRY_BACKOFF[attempt]
                    logger.warning(
                        "%s transient error (attempt %d/%d), switched key ...%s, retrying in %ds",
                        self.provider_name,
                        attempt + 1,
                        MAX_RETRIES,
                        new_key[-6:],
                        wait,
                    )
                    time.sleep(wait)
                    continue
                logger.exception("%s invocation failed.", self.provider_name)
                raise
        raise last_exc  # type: ignore[misc]
