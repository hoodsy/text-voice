from app.models.schemas import SummaryLength, VoiceProfile
from app.models.settings import get_settings
from app.services.chunker import chunk_text, needs_chunking
from app.services.llm_client import LLMClient

# Compression ratios for each summary length
COMPRESSION_RATIOS = {
	SummaryLength.SHORT: (0.10, 0.20),  # 10-20% of original
	SummaryLength.MEDIUM: (0.25, 0.35),  # 25-35% of original
	SummaryLength.LONG: (0.40, 0.50),  # 40-50% of original
}

# Minimum word counts to ensure summaries aren't too short
MIN_WORDS = {
	SummaryLength.SHORT: 20,
	SummaryLength.MEDIUM: 50,
	SummaryLength.LONG: 100,
}

# For hierarchical summarization, chunk summaries target these lengths
CHUNK_SUMMARY_WORDS = {
	SummaryLength.SHORT: 150,
	SummaryLength.MEDIUM: 250,
	SummaryLength.LONG: 400,
}


def build_voice_instructions(voice_profile: VoiceProfile) -> str:
	"""Build instructions for preserving voice based on the profile."""
	instructions = []

	# Sentence length guidance
	if voice_profile.sentence_length_avg < 15:
		instructions.append("Use short, punchy sentences.")
	elif voice_profile.sentence_length_avg > 25:
		instructions.append("Use longer, more complex sentences with multiple clauses.")
	else:
		instructions.append("Use moderate sentence lengths, mixing short and longer sentences.")

	# Hedging guidance
	if voice_profile.hedging_score > 0.3:
		instructions.append(
			"Use hedging language (may, might, could, suggests, appears) frequently to maintain cautious tone."
		)
	elif voice_profile.hedging_score < 0.1:
		instructions.append("Be direct and assertive. Avoid hedging language.")

	# Formality guidance
	if voice_profile.formality_score > 0.7:
		instructions.append("Maintain a formal, academic tone. Avoid contractions.")
	elif voice_profile.formality_score < 0.3:
		instructions.append("Use an informal, conversational tone. Contractions are acceptable.")
	else:
		instructions.append("Use a balanced tone, neither too formal nor too casual.")

	# Passive voice guidance
	if voice_profile.passive_voice_ratio > 0.4:
		instructions.append("Use passive voice constructions where appropriate.")
	elif voice_profile.passive_voice_ratio < 0.1:
		instructions.append("Prefer active voice throughout.")

	# Jargon guidance
	if voice_profile.jargon_density > 0.3:
		instructions.append("Preserve technical terminology and domain-specific jargon.")
	elif voice_profile.jargon_density < 0.1:
		instructions.append("Use plain, accessible language. Avoid unnecessary jargon.")

	return " ".join(instructions)


def get_target_word_count(length: SummaryLength, input_word_count: int) -> tuple[int, int]:
	"""Calculate target word count range based on input length and desired compression."""
	min_ratio, max_ratio = COMPRESSION_RATIOS[length]
	min_words = MIN_WORDS[length]

	target_min = max(min_words, int(input_word_count * min_ratio))
	target_max = max(min_words + 10, int(input_word_count * max_ratio))

	# Ensure target is always less than input
	if target_max >= input_word_count:
		target_max = max(min_words, int(input_word_count * 0.75))
		target_min = max(min_words, int(input_word_count * 0.5))

	return target_min, target_max


def get_length_instruction(length: SummaryLength, input_word_count: int) -> str:
	"""Get word count guidance based on desired length and input size."""
	target_min, target_max = get_target_word_count(length, input_word_count)

	match length:
		case SummaryLength.SHORT:
			return f"Create a brief, concise summary of {target_min}-{target_max} words."
		case SummaryLength.MEDIUM:
			return f"Create a balanced summary of {target_min}-{target_max} words."
		case SummaryLength.LONG:
			return f"Create a comprehensive summary of {target_min}-{target_max} words."


def get_technicality_instruction(level: int) -> str:
	"""Get technicality guidance based on level (1-5)."""
	match level:
		case 1:
			return "Explain as if to a general audience with no background knowledge. Use simple terms and analogies."
		case 2:
			return "Explain as if to an educated layperson. Briefly define technical terms."
		case 3:
			return "Write for someone with basic familiarity with the field. Some technical terms can be used without explanation."
		case 4:
			return "Write for a knowledgeable reader in the field. Use appropriate technical vocabulary."
		case 5:
			return "Write for an expert audience. Assume full familiarity with technical concepts and terminology."


def summarize_chunk(
	llm_client: LLMClient,
	chunk: str,
	chunk_index: int,
	total_chunks: int,
	target_words: int,
	technicality: int = 3,
) -> str:
	"""Summarize a single chunk of text."""
	system_prompt = f"""You are summarizing part {chunk_index + 1} of {total_chunks} of a longer document.
Create a summary of approximately {target_words} words that captures the key points.
{get_technicality_instruction(technicality)}
Focus on main ideas, key events, and important details. Be concise."""

	prompt = f"""Summarize this section in approximately {target_words} words:

---
{chunk}
---

Provide only the summary, without preamble."""

	return llm_client.generate(prompt, system_prompt)


def combine_summaries(
	llm_client: LLMClient,
	chunk_summaries: list[str],
	length: SummaryLength,
	technicality: int,
	voice_profile: VoiceProfile | None = None,
	preserve_voice: bool = True,
) -> str:
	"""Combine multiple chunk summaries into a final summary."""
	combined_text = "\n\n---\n\n".join(
		[f"Section {i + 1}:\n{s}" for i, s in enumerate(chunk_summaries)]
	)
	combined_word_count = len(combined_text.split())

	target_min, target_max = get_target_word_count(length, combined_word_count)

	system_parts = [
		"You are combining multiple section summaries into one cohesive final summary.",
		"Your task is to synthesize these summaries while eliminating redundancy.",
		f"Create a {length.value} summary of {target_min}-{target_max} words.",
		get_technicality_instruction(technicality),
	]

	if preserve_voice and voice_profile:
		voice_instructions = build_voice_instructions(voice_profile)
		system_parts.append(f"Voice preservation: {voice_instructions}")

	system_parts.append("Ensure the summary flows naturally and covers all major points.")

	system_prompt = "\n".join(system_parts)

	prompt = f"""Combine these section summaries into one cohesive summary of {target_min}-{target_max} words:

{combined_text}

Create a unified summary that flows naturally. Provide only the summary, without preamble."""

	return llm_client.generate(prompt, system_prompt)


def generate_summary(
	llm_client: LLMClient,
	text: str,
	voice_profile: VoiceProfile | None = None,
	length: SummaryLength = SummaryLength.MEDIUM,
	technicality: int = 3,
	preserve_voice: bool = True,
) -> str:
	"""
	Generate a summary of the given text.

	For long texts (books, long documents), uses hierarchical summarization:
	1. Split text into chunks
	2. Summarize each chunk
	3. Combine chunk summaries into final summary

	Args:
		llm_client: The LLM client to use for generation
		text: The text to summarize
		voice_profile: Optional voice profile to preserve
		length: Desired summary length
		technicality: Technical level (1-5)
		preserve_voice: Whether to preserve the author's voice

	Returns:
		The generated summary
	"""
	settings = get_settings()
	input_word_count = len(text.split())

	# Check if text needs hierarchical summarization
	if needs_chunking(text, settings.chunk_threshold_words):
		return _generate_hierarchical_summary(
			llm_client=llm_client,
			text=text,
			voice_profile=voice_profile,
			length=length,
			technicality=technicality,
			preserve_voice=preserve_voice,
		)

	# Standard single-pass summarization for shorter texts
	target_min, target_max = get_target_word_count(length, input_word_count)

	system_parts = [
		"You are an expert summarizer. Your summaries are ALWAYS shorter than the original text.",
		f"The original text is {input_word_count} words. Your summary MUST be shorter.",
		get_length_instruction(length, input_word_count),
		get_technicality_instruction(technicality),
	]

	if preserve_voice and voice_profile:
		voice_instructions = build_voice_instructions(voice_profile)
		system_parts.append(f"Voice preservation: {voice_instructions}")

	system_parts.append(
		"Focus on the key points and main arguments. Be concise and avoid redundancy."
	)

	system_prompt = "\n".join(system_parts)

	prompt = f"""Summarize the following text in {target_min}-{target_max} words:

---
{text}
---

IMPORTANT: Your summary must be {target_max} words or fewer. Provide only the summary, without any preamble."""

	return llm_client.generate(prompt, system_prompt)


def _generate_hierarchical_summary(
	llm_client: LLMClient,
	text: str,
	voice_profile: VoiceProfile | None = None,
	length: SummaryLength = SummaryLength.MEDIUM,
	technicality: int = 3,
	preserve_voice: bool = True,
) -> str:
	"""Generate summary using hierarchical map-reduce approach for long texts."""
	settings = get_settings()

	# Split text into chunks
	chunks = chunk_text(
		text,
		max_words=settings.max_chunk_words,
		overlap_words=settings.chunk_overlap_words,
	)

	# If voice profile is needed but not provided, analyze a sample
	# (The caller should handle this, but we note it here)

	# Determine target words per chunk summary
	chunk_target_words = CHUNK_SUMMARY_WORDS[length]

	# Map phase: summarize each chunk
	chunk_summaries = []
	for i, chunk in enumerate(chunks):
		summary = summarize_chunk(
			llm_client=llm_client,
			chunk=chunk,
			chunk_index=i,
			total_chunks=len(chunks),
			target_words=chunk_target_words,
			technicality=technicality,
		)
		chunk_summaries.append(summary)

	# Reduce phase: combine summaries
	# If combined summaries are still too long, we could recurse,
	# but for most books one level should suffice
	final_summary = combine_summaries(
		llm_client=llm_client,
		chunk_summaries=chunk_summaries,
		length=length,
		technicality=technicality,
		voice_profile=voice_profile,
		preserve_voice=preserve_voice,
	)

	return final_summary
