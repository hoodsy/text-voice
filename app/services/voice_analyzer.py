import re
import statistics

from app.models.schemas import VoiceProfile

# Hedging words and phrases
HEDGING_WORDS = {
	"may",
	"might",
	"could",
	"would",
	"should",
	"possibly",
	"perhaps",
	"probably",
	"likely",
	"unlikely",
	"suggests",
	"appears",
	"seems",
	"indicates",
	"approximately",
	"roughly",
	"somewhat",
	"relatively",
	"generally",
	"typically",
	"often",
	"sometimes",
	"arguably",
	"potentially",
}

# Common contractions
CONTRACTIONS = {
	"n't",
	"'re",
	"'ve",
	"'ll",
	"'d",
	"'m",
	"'s",
	"won't",
	"can't",
	"don't",
	"doesn't",
	"didn't",
	"isn't",
	"aren't",
	"wasn't",
	"weren't",
	"haven't",
	"hasn't",
	"hadn't",
	"wouldn't",
	"couldn't",
	"shouldn't",
	"let's",
	"that's",
	"there's",
	"here's",
	"what's",
	"who's",
	"it's",
	"he's",
	"she's",
	"i'm",
	"you're",
	"we're",
	"they're",
	"i've",
	"you've",
	"we've",
	"they've",
	"i'll",
	"you'll",
	"we'll",
	"they'll",
	"i'd",
	"you'd",
	"we'd",
	"they'd",
}

# Technical/academic jargon indicators (domain-agnostic patterns)
JARGON_PATTERNS = [
	r"\b\w+ization\b",
	r"\b\w+ification\b",
	r"\b\w+ological\b",
	r"\b\w+ometric\b",
	r"\b\w+ality\b",
	r"\bparadigm\b",
	r"\bmethodology\b",
	r"\bframework\b",
	r"\bontology\b",
	r"\bepistemolog\w*\b",
	r"\bheuristic\b",
	r"\bsynthesis\b",
	r"\banalysis\b",
	r"\bhypothesis\b",
	r"\btheorem\b",
	r"\bcorollary\b",
	r"\blemma\b",
	r"\balgorithm\b",
	r"\boptimization\b",
	r"\bparameterization\b",
	r"\binstantiation\b",
]

# Passive voice indicators
PASSIVE_PATTERNS = [
	r"\b(?:is|are|was|were|be|been|being)\s+\w+ed\b",
	r"\b(?:is|are|was|were|be|been|being)\s+\w+en\b",
]


def split_sentences(text: str) -> list[str]:
	"""Split text into sentences."""
	# Handle common abbreviations
	text = re.sub(
		r"\b(Mr|Mrs|Ms|Dr|Prof|Sr|Jr|vs|etc|i\.e|e\.g)\.", r"\1<DOT>", text, flags=re.IGNORECASE
	)

	# Split on sentence boundaries
	sentences = re.split(r"[.!?]+", text)

	# Restore dots in abbreviations and clean up
	sentences = [s.replace("<DOT>", ".").strip() for s in sentences]

	# Filter out empty sentences
	return [s for s in sentences if s and len(s.split()) > 2]


def count_words(text: str) -> int:
	"""Count words in text."""
	return len(text.split())


def analyze_voice(text: str) -> VoiceProfile:
	"""
	Analyze the voice/style patterns in the given text.

	Args:
		text: The text to analyze

	Returns:
		VoiceProfile containing various style metrics
	"""
	text_lower = text.lower()
	words = text.split()
	word_count = len(words)
	sentences = split_sentences(text)
	sentence_count = len(sentences)

	if sentence_count == 0:
		# Return default profile for very short text
		return VoiceProfile(
			sentence_length_avg=0,
			sentence_length_std=0,
			hedging_score=0,
			formality_score=0.5,
			jargon_density=0,
			passive_voice_ratio=0,
			contraction_ratio=0,
		)

	# Sentence length statistics
	sentence_lengths = [len(s.split()) for s in sentences]
	avg_sentence_length = statistics.mean(sentence_lengths)
	std_sentence_length = statistics.stdev(sentence_lengths) if len(sentence_lengths) > 1 else 0

	# Hedging score
	hedging_sentences = 0
	for sentence in sentences:
		sentence_lower = sentence.lower()
		if any(word in sentence_lower.split() for word in HEDGING_WORDS):
			hedging_sentences += 1
	hedging_score = hedging_sentences / sentence_count

	# Contraction ratio
	contraction_count = sum(
		1 for word in words if word.lower() in CONTRACTIONS or "'" in word.lower()
	)
	contraction_ratio = contraction_count / word_count if word_count > 0 else 0

	# Passive voice ratio
	passive_count = 0
	for sentence in sentences:
		for pattern in PASSIVE_PATTERNS:
			if re.search(pattern, sentence, re.IGNORECASE):
				passive_count += 1
				break
	passive_voice_ratio = passive_count / sentence_count

	# Jargon density
	jargon_matches = 0
	for pattern in JARGON_PATTERNS:
		jargon_matches += len(re.findall(pattern, text_lower))
	jargon_density = min(1.0, jargon_matches / word_count * 10) if word_count > 0 else 0

	# Formality score (composite)
	# Higher = more formal
	# Factors: low contractions, high passive voice, high jargon, longer sentences
	formality_components = [
		1 - contraction_ratio,  # Fewer contractions = more formal
		passive_voice_ratio,  # More passive = more formal
		jargon_density,  # More jargon = more formal
		min(1.0, avg_sentence_length / 25),  # Longer sentences = more formal (capped at 25 words)
	]
	formality_score = statistics.mean(formality_components)

	return VoiceProfile(
		sentence_length_avg=round(avg_sentence_length, 2),
		sentence_length_std=round(std_sentence_length, 2),
		hedging_score=round(hedging_score, 3),
		formality_score=round(formality_score, 3),
		jargon_density=round(jargon_density, 3),
		passive_voice_ratio=round(passive_voice_ratio, 3),
		contraction_ratio=round(contraction_ratio, 3),
	)
