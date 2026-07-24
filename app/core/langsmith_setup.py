"""Push LangSmith / LangChain tracing settings into process env.

LangChain auto-instruments when LANGCHAIN_TRACING_V2=true and
LANGCHAIN_API_KEY are present in os.environ (not only pydantic settings).
"""

from __future__ import annotations

import os

from app.core.config import settings


def configure_langsmith() -> bool:
    """Export tracing env vars. Returns True when tracing is enabled."""
    enabled = bool(settings.LANGCHAIN_TRACING_V2)
    api_key = (settings.LANGCHAIN_API_KEY or "").strip()
    project = (settings.LANGCHAIN_PROJECT or "shift-left-qa-platform").strip()

    if enabled and api_key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = api_key
        os.environ["LANGCHAIN_PROJECT"] = project
        # Newer SDK also reads LANGSMITH_* aliases
        os.environ["LANGSMITH_TRACING"] = "true"
        os.environ["LANGSMITH_API_KEY"] = api_key
        os.environ["LANGSMITH_PROJECT"] = project
        return True

    os.environ.setdefault("LANGCHAIN_TRACING_V2", "false")
    os.environ.setdefault("LANGSMITH_TRACING", "false")
    return False
