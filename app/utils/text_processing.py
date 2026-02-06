import re


def clean_text(text: str) -> str:
	"""
	Clean and normalize text for processing.

	Args:
		text: Raw text to clean

	Returns:
		Cleaned text
	"""
	# Normalize whitespace
	text = re.sub(r"\s+", " ", text)

	# Remove control characters except newlines
	text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

	# Normalize quotes
	text = text.replace(""", '"').replace(""", '"')
	text = text.replace("'", "'").replace("'", "'")

	# Normalize dashes
	text = text.replace("—", "-").replace("–", "-")

	return text.strip()


def truncate_text(text: str, max_words: int = 10000) -> str:
	"""
	Truncate text to a maximum number of words.

	Args:
		text: Text to truncate
		max_words: Maximum number of words

	Returns:
		Truncated text
	"""
	words = text.split()
	if len(words) <= max_words:
		return text
	return " ".join(words[:max_words]) + "..."


def count_words(text: str) -> int:
	"""Count the number of words in text."""
	return len(text.split())


def estimate_reading_time(text: str, wpm: int = 200) -> int:
	"""
	Estimate reading time in minutes.

	Args:
		text: Text to estimate
		wpm: Words per minute (default 200)

	Returns:
		Estimated reading time in minutes
	"""
	word_count = count_words(text)
	return max(1, round(word_count / wpm))
