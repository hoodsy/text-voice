from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	"""Application settings loaded from environment variables."""

	model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

	# LLM Provider
	llm_provider: Literal["groq", "ollama"] = "groq"

	# Groq Configuration
	groq_api_key: str = ""
	groq_model: str = "llama-3.1-70b-versatile"

	# Ollama Configuration
	ollama_base_url: str = "http://localhost:11434"
	ollama_model: str = "llama3.1:70b"

	# API Configuration
	api_host: str = "0.0.0.0"
	api_port: int = 8000
	debug: bool = True

	# File Upload
	max_file_size_mb: int = 10

	# Chunking Configuration (for long texts like books)
	chunk_threshold_words: int = 4000  # Texts longer than this get chunked
	max_chunk_words: int = 3000  # Maximum words per chunk
	chunk_overlap_words: int = 100  # Overlap between chunks for context

	@property
	def max_file_size_bytes(self) -> int:
		return self.max_file_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
	"""Get cached settings instance."""
	return Settings()
