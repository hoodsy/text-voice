from enum import StrEnum

from pydantic import BaseModel, Field


class SummaryLength(StrEnum):
	SHORT = "short"
	MEDIUM = "medium"
	LONG = "long"


class VoiceProfile(BaseModel):
	"""Voice/style profile extracted from text."""

	sentence_length_avg: float = Field(description="Average number of words per sentence")
	sentence_length_std: float = Field(description="Standard deviation of sentence length")
	hedging_score: float = Field(
		ge=0, le=1, description="Proportion of sentences containing hedging language"
	)
	formality_score: float = Field(ge=0, le=1, description="Formality score (0=informal, 1=formal)")
	jargon_density: float = Field(
		ge=0, le=1, description="Proportion of words that are technical jargon"
	)
	passive_voice_ratio: float = Field(ge=0, le=1, description="Ratio of passive voice sentences")
	contraction_ratio: float = Field(
		ge=0, le=1, description="Ratio of contractions to expandable forms"
	)


class AnalyzeVoiceRequest(BaseModel):
	"""Request body for voice analysis."""

	text: str = Field(min_length=1, description="Text to analyze for voice/style patterns")


class AnalyzeVoiceResponse(BaseModel):
	"""Response for voice analysis."""

	voice_profile: VoiceProfile
	word_count: int
	sentence_count: int


class SummarizeRequest(BaseModel):
	"""Request body for summarization."""

	text: str = Field(min_length=1, description="Text to summarize")
	length: SummaryLength = Field(
		default=SummaryLength.MEDIUM, description="Desired summary length"
	)
	technicality: int = Field(
		default=3, ge=1, le=5, description="Technical level (1=simple, 5=expert)"
	)
	preserve_voice: bool = Field(
		default=True, description="Whether to preserve the author's voice/style"
	)


class SummarizeResponse(BaseModel):
	"""Response for summarization."""

	summary: str
	original_word_count: int
	summary_word_count: int
	compression_ratio: float
	voice_metrics: VoiceProfile | None = None


class LLMStatus(StrEnum):
	HEALTHY = "healthy"
	UNHEALTHY = "unhealthy"
	UNKNOWN = "unknown"


class HealthResponse(BaseModel):
	"""Health check response."""

	status: str = "ok"
	llm_provider: str
	llm_status: LLMStatus
	llm_model: str
