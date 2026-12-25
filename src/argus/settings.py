from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", frozen=True)
    llm_provider: Literal["fake", "ollama"] = "fake"
    llm_model: Literal["qwen2.5-coder:3b"] = "qwen2.5-coder:3b"
    llm_temperature: float = Field(0, ge=0, le=2)
    llm_max_tokens: int = Field(512, ge=1, le=2048)
    llm_timeout: float = Field(180, gt=0)
