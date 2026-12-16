import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

DEFAULT_DATABASE_URL = "postgresql://rtm:rtm@localhost:5432/rtm"


@dataclass(frozen=True)
class Settings:
    database_url: str
    timezone: ZoneInfo
    llm_api_key: str | None
    llm_base_url: str
    llm_model: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL),
            timezone=ZoneInfo(os.getenv("APP_TIMEZONE", "Asia/Kolkata")),
            llm_api_key=os.getenv("LLM_API_KEY") or None,
            llm_base_url=os.getenv("LLM_BASE_URL") or "https://api.groq.com/openai/v1",
            llm_model=os.getenv("LLM_MODEL") or "llama-3.3-70b-versatile",
        )
