from abc import ABC, abstractmethod
from functools import lru_cache

from groq import Groq
from ollama import Client as OllamaClient

from app.models.settings import Settings, get_settings


class LLMClient(ABC):
	"""Abstract base class for LLM clients."""

	@abstractmethod
	def generate(self, prompt: str, system_prompt: str | None = None) -> str:
		"""Generate a response from the LLM."""
		pass

	@abstractmethod
	def health_check(self) -> bool:
		"""Check if the LLM service is healthy."""
		pass

	@abstractmethod
	def get_model_name(self) -> str:
		"""Get the model name being used."""
		pass


class GroqLLMClient(LLMClient):
	"""Groq API client implementation."""

	def __init__(self, settings: Settings):
		self.settings = settings
		self.client = Groq(api_key=settings.groq_api_key)
		self.model = settings.groq_model

	def generate(self, prompt: str, system_prompt: str | None = None) -> str:
		messages = []
		if system_prompt:
			messages.append({"role": "system", "content": system_prompt})
		messages.append({"role": "user", "content": prompt})

		response = self.client.chat.completions.create(
			model=self.model,
			messages=messages,
			temperature=0.7,
			max_tokens=4096,
		)
		return response.choices[0].message.content

	def health_check(self) -> bool:
		try:
			# Simple test to verify API key works
			self.client.chat.completions.create(
				model=self.model,
				messages=[{"role": "user", "content": "Hi"}],
				max_tokens=5,
			)
			return True
		except Exception:
			return False

	def get_model_name(self) -> str:
		return self.model


class OllamaLLMClient(LLMClient):
	"""Ollama client implementation."""

	def __init__(self, settings: Settings):
		self.settings = settings
		self.client = OllamaClient(host=settings.ollama_base_url)
		self.model = settings.ollama_model

	def generate(self, prompt: str, system_prompt: str | None = None) -> str:
		messages = []
		if system_prompt:
			messages.append({"role": "system", "content": system_prompt})
		messages.append({"role": "user", "content": prompt})

		response = self.client.chat(
			model=self.model,
			messages=messages,
		)
		return response["message"]["content"]

	def health_check(self) -> bool:
		try:
			# Check if model is available
			models = self.client.list()
			model_names = [m["name"] for m in models.get("models", [])]
			# Check if our model (or a variant) is available
			return any(self.model.split(":")[0] in name for name in model_names)
		except Exception:
			return False

	def get_model_name(self) -> str:
		return self.model


@lru_cache
def get_llm_client() -> LLMClient:
	"""Factory function to get the appropriate LLM client based on settings."""
	settings = get_settings()

	if settings.llm_provider == "groq":
		return GroqLLMClient(settings)
	elif settings.llm_provider == "ollama":
		return OllamaLLMClient(settings)
	else:
		raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")
