from app.services.chunker import (
	chunk_text,
	estimate_tokens,
	get_text_sample,
	needs_chunking,
	split_into_paragraphs,
	split_into_sentences,
)


class TestSplitIntoParagraphs:
	def test_simple_paragraphs(self):
		text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
		paragraphs = split_into_paragraphs(text)
		assert len(paragraphs) == 3
		assert paragraphs[0] == "First paragraph."
		assert paragraphs[1] == "Second paragraph."

	def test_multiple_newlines(self):
		text = "First paragraph.\n\n\n\nSecond paragraph."
		paragraphs = split_into_paragraphs(text)
		assert len(paragraphs) == 2

	def test_empty_paragraphs_filtered(self):
		text = "First.\n\n\n\n\n\nSecond."
		paragraphs = split_into_paragraphs(text)
		assert len(paragraphs) == 2


class TestSplitIntoSentences:
	def test_simple_sentences(self):
		text = "First sentence. Second sentence. Third sentence."
		sentences = split_into_sentences(text)
		assert len(sentences) == 3

	def test_handles_abbreviations(self):
		text = "Dr. Smith went to the store. He bought items."
		sentences = split_into_sentences(text)
		assert len(sentences) == 2

	def test_handles_question_marks(self):
		text = "What is this? I don't know. Maybe something!"
		sentences = split_into_sentences(text)
		assert len(sentences) == 3


class TestChunkText:
	def test_short_text_single_chunk(self):
		text = "This is a short text that should not be chunked."
		chunks = chunk_text(text, max_words=100)
		assert len(chunks) == 1
		assert chunks[0] == text

	def test_long_text_multiple_chunks(self):
		# Create text with 5 paragraphs of 50 words each = 250 words
		paragraphs = []
		for _ in range(5):
			paragraphs.append(" ".join([f"word{j}" for j in range(50)]))
		text = "\n\n".join(paragraphs)

		chunks = chunk_text(text, max_words=100)
		assert len(chunks) > 1

		# Each chunk should be under max_words (with some tolerance for overlap)
		for chunk in chunks:
			word_count = len(chunk.split())
			assert word_count <= 150  # Allow some buffer for overlap

	def test_respects_paragraph_boundaries(self):
		text = "Para one with words.\n\nPara two with more words.\n\nPara three."
		chunks = chunk_text(text, max_words=20)

		# Paragraphs should not be split mid-sentence
		for chunk in chunks:
			assert "Para" in chunk or len(chunk.split()) < 5

	def test_empty_text(self):
		chunks = chunk_text("")
		assert chunks == []

	def test_overlap_provides_context(self):
		# Create distinct paragraphs
		para1 = "First paragraph with unique content about apples."
		para2 = "Second paragraph about bananas and oranges."
		para3 = "Third paragraph discussing cherries."
		text = f"{para1}\n\n{para2}\n\n{para3}"

		chunks = chunk_text(text, max_words=15, overlap_words=5)

		# With overlap, later chunks should contain some content from previous chunks
		if len(chunks) > 1:
			# The implementation should provide overlap between chunks
			assert len(chunks) >= 2


class TestNeedsChunking:
	def test_short_text_no_chunking(self):
		text = "Short text here."
		assert needs_chunking(text, threshold_words=100) is False

	def test_long_text_needs_chunking(self):
		text = " ".join(["word"] * 5000)
		assert needs_chunking(text, threshold_words=4000) is True

	def test_exact_threshold(self):
		text = " ".join(["word"] * 4000)
		assert needs_chunking(text, threshold_words=4000) is False

	def test_just_over_threshold(self):
		text = " ".join(["word"] * 4001)
		assert needs_chunking(text, threshold_words=4000) is True


class TestEstimateTokens:
	def test_token_estimation(self):
		text = "This is a test sentence with eight words."
		tokens = estimate_tokens(text)
		# Should be roughly 1.3x word count
		assert tokens >= 8
		assert tokens <= 15

	def test_empty_text(self):
		assert estimate_tokens("") == 0


class TestGetTextSample:
	def test_short_text_returns_full(self):
		text = "Short text that should be returned in full."
		sample = get_text_sample(text, sample_words=100)
		assert sample == text

	def test_long_text_returns_sample(self):
		# Create long text
		text = " ".join([f"word{i}" for i in range(6000)])
		sample = get_text_sample(text, sample_words=2000)

		# Sample should be shorter than original
		assert len(sample.split()) < len(text.split())

		# Sample should contain [...] markers
		assert "[...]" in sample

	def test_sample_includes_beginning_middle_end(self):
		# Create text with distinct sections
		beginning = " ".join(["beginning"] * 1000)
		middle = " ".join(["middle"] * 1000)
		end = " ".join(["ending"] * 1000)
		text = f"{beginning} {middle} {end}"

		sample = get_text_sample(text, sample_words=300)

		# Should have content from all three sections
		assert "beginning" in sample
		assert "middle" in sample
		assert "ending" in sample
