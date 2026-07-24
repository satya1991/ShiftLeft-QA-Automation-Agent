from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str
    APP_VERSION: str
    ENVIRONMENT: str
    DEBUG: bool

    LLM_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_API_KEY_2: str = ""
    GEMINI_API_KEY_3: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-5"
    # One Groq key per agent (preferred). Legacy GROQ_API_KEY / _2 remain as fallbacks.
    GROQ_API_KEY: str = ""
    GROQ_API_KEY_2: str = ""
    GROQ_API_KEY_CONTEXT: str = ""
    GROQ_API_KEY_CONTRACT: str = ""
    GROQ_API_KEY_QA_TEST_ARCHITECT: str = ""
    GROQ_API_KEY_DEVELOPER_GUIDELINE: str = ""
    GROQ_API_KEY_AUTOMATION_CODING: str = ""
    GROQ_API_KEY_FAILURE_ANALYSIS: str = ""
    # Comma-separated spare keys used after per-agent keys are rate-limited.
    GROQ_API_KEY_POOL: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"  # better JSON than openai/gpt-oss-*

    DATABASE_URL: str

    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    JIRA_BASE_URL: str = ""
    JIRA_EMAIL: str = ""
    JIRA_API_TOKEN: str = ""
    JIRA_PROJECT_KEY: str = ""
    JIRA_USE_MOCK: bool = False

    DOCKER_QA_ENABLED: bool = True
    DOCKER_QA_DEFAULT_IMAGE: str = "shiftleft-qa-demo:login"
    DOCKER_QA_CONTAINER_PORT: int = 80
    DOCKER_QA_HEALTH_TIMEOUT_SEC: int = 60

    # Validation failure → Developer Guideline loop (safety ceiling)
    MAX_VALIDATION_RETRIES: int = 10

    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_API_KEY: str = ""
    LANGCHAIN_PROJECT: str = "shift-left-qa-platform"

    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def PROJECT_ROOT(self) -> Path:
        return Path(__file__).resolve().parents[2]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
