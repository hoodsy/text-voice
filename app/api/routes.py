from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.schemas import (
	AnalyzeVoiceRequest,
	AnalyzeVoiceResponse,
	HealthResponse,
	LLMStatus,
	SummarizeRequest,
	SummarizeResponse,
	SummaryLength,
)
from app.models.settings import get_settings
from app.services.llm_client import get_llm_client
from app.services.pdf_parser import PDFParseError, extract_text_from_pdf
from app.services.summarizer import generate_summary
from app.services.voice_analyzer import analyze_voice, count_words, split_sentences
from app.utils.text_processing import clean_text

router = APIRouter(prefix="/api/v1", tags=["api"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
	"""Check API and LLM provider health."""
	settings = get_settings()
	llm_client = get_llm_client()

	try:
		is_healthy = llm_client.health_check()
		llm_status = LLMStatus.HEALTHY if is_healthy else LLMStatus.UNHEALTHY
	except Exception:
		llm_status = LLMStatus.UNKNOWN

	return HealthResponse(
		status="ok",
		llm_provider=settings.llm_provider,
		llm_status=llm_status,
		llm_model=llm_client.get_model_name(),
	)


@router.post("/analyze-voice", response_model=AnalyzeVoiceResponse)
async def analyze_voice_endpoint(request: AnalyzeVoiceRequest) -> AnalyzeVoiceResponse:
	"""Analyze voice/style patterns in text."""
	text = clean_text(request.text)

	if not text:
		raise HTTPException(status_code=400, detail="Text cannot be empty")

	voice_profile = analyze_voice(text)
	word_count = count_words(text)
	sentence_count = len(split_sentences(text))

	return AnalyzeVoiceResponse(
		voice_profile=voice_profile,
		word_count=word_count,
		sentence_count=sentence_count,
	)


@router.post("/analyze-voice/upload", response_model=AnalyzeVoiceResponse)
async def analyze_voice_upload(file: UploadFile = File(...)) -> AnalyzeVoiceResponse:
	"""Analyze voice/style patterns from an uploaded PDF."""
	settings = get_settings()

	if not file.filename or not file.filename.lower().endswith(".pdf"):
		raise HTTPException(status_code=400, detail="Only PDF files are supported")

	content = await file.read()

	if len(content) > settings.max_file_size_bytes:
		raise HTTPException(
			status_code=413,
			detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB",
		)

	try:
		text = extract_text_from_pdf(content)
	except PDFParseError as e:
		raise HTTPException(status_code=400, detail=str(e)) from e

	text = clean_text(text)
	voice_profile = analyze_voice(text)
	word_count = count_words(text)
	sentence_count = len(split_sentences(text))

	return AnalyzeVoiceResponse(
		voice_profile=voice_profile,
		word_count=word_count,
		sentence_count=sentence_count,
	)


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize_endpoint(request: SummarizeRequest) -> SummarizeResponse:
	"""Generate a voice-preserving summary of the text."""
	text = clean_text(request.text)

	if not text:
		raise HTTPException(status_code=400, detail="Text cannot be empty")

	llm_client = get_llm_client()

	# Analyze voice if preservation is requested
	voice_profile = None
	if request.preserve_voice:
		voice_profile = analyze_voice(text)

	try:
		summary = generate_summary(
			llm_client=llm_client,
			text=text,
			voice_profile=voice_profile,
			length=request.length,
			technicality=request.technicality,
			preserve_voice=request.preserve_voice,
		)
	except Exception as e:
		raise HTTPException(status_code=500, detail=f"Failed to generate summary: {e}") from e

	original_word_count = count_words(text)
	summary_word_count = count_words(summary)
	compression_ratio = (
		round(summary_word_count / original_word_count, 3) if original_word_count > 0 else 0
	)

	return SummarizeResponse(
		summary=summary,
		original_word_count=original_word_count,
		summary_word_count=summary_word_count,
		compression_ratio=compression_ratio,
		voice_metrics=voice_profile,
	)


@router.post("/summarize/upload", response_model=SummarizeResponse)
async def summarize_upload(
	file: UploadFile = File(...),
	length: SummaryLength = SummaryLength.MEDIUM,
	technicality: int = 3,
	preserve_voice: bool = True,
) -> SummarizeResponse:
	"""Generate a voice-preserving summary from an uploaded PDF."""
	settings = get_settings()

	if not file.filename or not file.filename.lower().endswith(".pdf"):
		raise HTTPException(status_code=400, detail="Only PDF files are supported")

	content = await file.read()

	if len(content) > settings.max_file_size_bytes:
		raise HTTPException(
			status_code=413,
			detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB",
		)

	try:
		text = extract_text_from_pdf(content)
	except PDFParseError as e:
		raise HTTPException(status_code=400, detail=str(e)) from e

	text = clean_text(text)

	if not text:
		raise HTTPException(status_code=400, detail="No text could be extracted from PDF")

	llm_client = get_llm_client()

	# Analyze voice if preservation is requested
	voice_profile = None
	if preserve_voice:
		voice_profile = analyze_voice(text)

	try:
		summary = generate_summary(
			llm_client=llm_client,
			text=text,
			voice_profile=voice_profile,
			length=length,
			technicality=technicality,
			preserve_voice=preserve_voice,
		)
	except Exception as e:
		raise HTTPException(status_code=500, detail=f"Failed to generate summary: {e}") from e

	original_word_count = count_words(text)
	summary_word_count = count_words(summary)
	compression_ratio = (
		round(summary_word_count / original_word_count, 3) if original_word_count > 0 else 0
	)

	return SummarizeResponse(
		summary=summary,
		original_word_count=original_word_count,
		summary_word_count=summary_word_count,
		compression_ratio=compression_ratio,
		voice_metrics=voice_profile,
	)
