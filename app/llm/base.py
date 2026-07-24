import json
import logging
import re
from abc import ABC, abstractmethod
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)


class BaseLLM(ABC):

    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass

    @abstractmethod
    def invoke(self, *, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        pass

    def _build_messages(self, *, system_prompt: str, user_prompt: str):
        return [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

    def _normalize_content(self, content: Any) -> str:
        if content is None:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    text = item.get("text") or item.get("content") or ""
                    if text:
                        parts.append(str(text))
                else:
                    text = getattr(item, "text", None)
                    if text:
                        parts.append(str(text))
                    else:
                        parts.append(str(item))
            return "\n".join(parts)
        return str(content)

    def _extract_json(self, content: Any) -> str:
        content = self._normalize_content(content).strip()
        content = re.sub(r"^```json", "", content, flags=re.IGNORECASE)
        content = re.sub(r"^```", "", content)
        content = re.sub(r"```$", "", content)
        content = content.strip()

        fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL | re.IGNORECASE)
        if fence:
            return fence.group(1).strip()

        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            return match.group()
        return content

    def _repair_json(self, text: str) -> str:
        repaired = text.strip()
        repaired = repaired.replace("\ufeff", "")
        repaired = re.sub(r",\s*([}\]])", r"\1", repaired)

        # Close an unfinished string if truncation cut mid-value.
        in_string = False
        escaped = False
        for ch in repaired:
            if in_string:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_string = False
            elif ch == '"':
                in_string = True
        if in_string:
            repaired += '"'

        repaired = re.sub(r",\s*$", "", repaired)
        open_braces = repaired.count("{") - repaired.count("}")
        open_brackets = repaired.count("[") - repaired.count("]")
        if open_brackets > 0:
            repaired += "]" * open_brackets
        if open_braces > 0:
            repaired += "}" * open_braces
        repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
        return repaired

    def _truncate_to_last_balanced_object(self, text: str) -> str:
        """If JSON is truncated mid-structure, keep the longest prefix that parses."""
        cleaned = text.strip()
        if not cleaned.startswith("{"):
            return cleaned
        for end in range(len(cleaned), 1, -1):
            chunk = cleaned[:end].rstrip()
            if chunk[-1] not in ("}", "]"):
                continue
            try:
                parsed = json.loads(chunk)
                if isinstance(parsed, dict):
                    return chunk
            except json.JSONDecodeError:
                repaired = self._repair_json(chunk)
                try:
                    parsed = json.loads(repaired)
                    if isinstance(parsed, dict):
                        return repaired
                except json.JSONDecodeError:
                    continue
        return self._repair_json(cleaned)

    def _parse_json(self, content: Any) -> dict[str, Any]:
        cleaned = self._extract_json(content)
        candidates = [
            cleaned,
            self._repair_json(cleaned),
            self._truncate_to_last_balanced_object(cleaned),
        ]

        last_error: Exception | None = None
        for candidate in candidates:
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
                if isinstance(parsed, list):
                    return {"items": parsed}
            except json.JSONDecodeError as ex:
                last_error = ex

        logger.error(
            "Invalid JSON returned by %s. Preview: %s",
            self.provider_name,
            cleaned[:500],
        )
        raise ValueError(f"{self.provider_name} returned invalid JSON.") from last_error

    def _validate_response(self, response: Any) -> None:
        if response is None:
            raise ValueError("LLM returned None.")
        if not hasattr(response, "content"):
            raise ValueError("LLM response has no content.")

    def _log_request(self) -> None:
        logger.info("Calling %s...", self.provider_name)

    def _log_response(self) -> None:
        logger.info("%s response received.", self.provider_name)
