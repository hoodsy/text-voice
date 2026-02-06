import re

# Approximate tokens per word (conservative estimate)
TOKENS_PER_WORD = 1.3


def estimate_tokens(text: str) -> int:
	"""Estimate the number of tokens in text."""
	word_count = len(text.split())
	return int(word_count * TOKENS_PER_WORD)


def split_into_paragraphs(text: str) -> list[str]:
	"""Split text into paragraphs."""
	# Split on double newlines or multiple newlines
	paragraphs = re.split(r"\n\s*\n", text)
	# Filter out empty paragraphs and strip whitespace
	return [p.strip() for p in paragraphs if p.strip()]


def split_into_sentences(text: str) -> list[str]:
	"""Split text into sentences."""
	# Handle common abbreviations
	text = re.sub(
		r"\b(Mr|Mrs|Ms|Dr|Prof|Sr|Jr|vs|etc|i\.e|e\.g)\.", r"\1<DOT>", text, flags=re.IGNORECASE
	)
	# Split on sentence boundaries
	sentences = re.split(r"(?<=[.!?])\s+", text)
	# Restore dots and clean up
	return [s.replace("<DOT>", ".").strip() for s in sentences if s.strip()]


def chunk_text(
	text: str,
	max_words: int = 3000,
	overlap_words: int = 100,
) -> list[str]:
	"""
	Split text into chunks of approximately max_words, respecting paragraph boundaries.

	Args:
		text: The text to chunk
		max_words: Maximum words per chunk
		overlap_words: Number of words to overlap between chunks for context

	Returns:
		List of text chunks
	"""
	paragraphs = split_into_paragraphs(text)

	if not paragraphs:
		return [text] if text.strip() else []

	chunks = []
	current_chunk: list[str] = []
	current_word_count = 0

	for paragraph in paragraphs:
		paragraph_words = len(paragraph.split())

		# If a single paragraph exceeds max_words, split it by sentences
		if paragraph_words > max_words:
			# First, add any accumulated content as a chunk
			if current_chunk:
				chunks.append("\n\n".join(current_chunk))
				current_chunk = []
				current_word_count = 0

			# Split the large paragraph by sentences
			sentences = split_into_sentences(paragraph)
			sentence_chunk: list[str] = []
			sentence_word_count = 0

			for sentence in sentences:
				sentence_words = len(sentence.split())

				if sentence_word_count + sentence_words > max_words and sentence_chunk:
					chunks.append(" ".join(sentence_chunk))
					# Keep overlap from end of previous chunk
					overlap_text = " ".join(sentence_chunk[-2:]) if len(sentence_chunk) >= 2 else ""
					sentence_chunk = [overlap_text] if overlap_text else []
					sentence_word_count = len(overlap_text.split())

				sentence_chunk.append(sentence)
				sentence_word_count += sentence_words

			if sentence_chunk:
				chunks.append(" ".join(sentence_chunk))

		# If adding this paragraph would exceed limit, start a new chunk
		elif current_word_count + paragraph_words > max_words and current_chunk:
			chunks.append("\n\n".join(current_chunk))

			# Create overlap by keeping last paragraph(s) up to overlap_words
			overlap_paragraphs: list[str] = []
			overlap_count = 0
			for p in reversed(current_chunk):
				p_words = len(p.split())
				if overlap_count + p_words <= overlap_words:
					overlap_paragraphs.insert(0, p)
					overlap_count += p_words
				else:
					break

			current_chunk = overlap_paragraphs + [paragraph]
			current_word_count = overlap_count + paragraph_words

		else:
			current_chunk.append(paragraph)
			current_word_count += paragraph_words

	# Don't forget the last chunk
	if current_chunk:
		chunks.append("\n\n".join(current_chunk))

	return chunks


def needs_chunking(text: str, threshold_words: int = 4000) -> bool:
	"""Check if text needs to be chunked based on word count."""
	word_count = len(text.split())
	return word_count > threshold_words


def get_text_sample(text: str, sample_words: int = 2000) -> str:
	"""
	Get a representative sample from text for voice analysis.
	Takes from beginning, middle, and end.
	"""
	words = text.split()
	total_words = len(words)

	if total_words <= sample_words:
		return text

	# Take roughly equal parts from beginning, middle, and end
	part_size = sample_words // 3

	beginning = " ".join(words[:part_size])
	middle_start = (total_words - part_size) // 2
	middle = " ".join(words[middle_start : middle_start + part_size])
	end = " ".join(words[-part_size:])

	return f"{beginning}\n\n[...]\n\n{middle}\n\n[...]\n\n{end}"
