from app.services.voice_analyzer import analyze_voice, split_sentences


class TestSplitSentences:
	def test_simple_sentences(self):
		text = "This is a sentence. This is another sentence. And a third one."
		sentences = split_sentences(text)
		assert len(sentences) == 3

	def test_handles_abbreviations(self):
		text = "Dr. Smith went to the store. He bought some items."
		sentences = split_sentences(text)
		assert len(sentences) == 2

	def test_handles_multiple_punctuation(self):
		text = "What is this?! I don't know... Maybe something."
		sentences = split_sentences(text)
		assert len(sentences) >= 2

	def test_filters_short_fragments(self):
		text = "This is valid. A. This is also valid."
		sentences = split_sentences(text)
		# "A" should be filtered out as too short
		assert all(len(s.split()) > 2 for s in sentences)


class TestAnalyzeVoice:
	def test_formal_academic_text(self):
		text = """
		The methodology employed in this study was designed to systematically
		investigate the phenomenon. Data was collected through standardized
		protocols. The results were analyzed using statistical methods.
		It was determined that the hypothesis was supported by the evidence.
		"""
		profile = analyze_voice(text)

		# Academic text should have higher formality
		assert profile.formality_score > 0.5
		# Should have some passive voice
		assert profile.passive_voice_ratio > 0.2
		# Should have low contraction ratio
		assert profile.contraction_ratio < 0.1

	def test_informal_conversational_text(self):
		text = """
		So I was thinking we could grab some coffee. It's been a while
		since we've hung out. I don't know about you, but I'm pretty
		tired of working from home. What do you think? Let's meet up!
		"""
		profile = analyze_voice(text)

		# Informal text should have lower formality
		assert profile.formality_score < 0.6
		# Should have contractions
		assert profile.contraction_ratio > 0

	def test_hedging_detection(self):
		text = """
		This may suggest that the effect could be significant. Perhaps
		the results indicate a possible trend. It appears that there
		might be a correlation, though this is somewhat uncertain.
		"""
		profile = analyze_voice(text)

		# Text with hedging words should have high hedging score
		assert profile.hedging_score > 0.5

	def test_direct_assertive_text(self):
		text = """
		The data proves the hypothesis. The results are conclusive.
		We found a strong correlation. The evidence is clear.
		"""
		profile = analyze_voice(text)

		# Direct text should have low hedging score
		assert profile.hedging_score < 0.3

	def test_short_sentences(self):
		text = "Short words here. Very brief. Quick points. Simple style."
		profile = analyze_voice(text)

		assert profile.sentence_length_avg < 5

	def test_long_sentences(self):
		text = """
		This is a much longer sentence that contains many words and clauses
		that extend the length significantly beyond what would be considered
		a short or even medium length sentence in most contexts.
		"""
		profile = analyze_voice(text)

		assert profile.sentence_length_avg > 15

	def test_empty_text_handling(self):
		text = ""
		profile = analyze_voice(text)

		assert profile.sentence_length_avg == 0
		assert profile.hedging_score == 0

	def test_jargon_detection(self):
		text = """
		The optimization algorithm utilizes a novel methodology for
		parameterization. The framework enables systematic analysis
		through standardization protocols.
		"""
		profile = analyze_voice(text)

		# Technical text should have higher jargon density
		assert profile.jargon_density > 0


class TestVoiceProfileBounds:
	def test_all_scores_in_valid_range(self):
		texts = [
			"Simple text here.",
			"The methodology was employed systematically.",
			"I can't believe it's happening! This is crazy!",
			"Perhaps this may suggest something could happen.",
		]

		for text in texts:
			profile = analyze_voice(text)

			assert 0 <= profile.hedging_score <= 1
			assert 0 <= profile.formality_score <= 1
			assert 0 <= profile.jargon_density <= 1
			assert 0 <= profile.passive_voice_ratio <= 1
			assert 0 <= profile.contraction_ratio <= 1
			assert profile.sentence_length_avg >= 0
			assert profile.sentence_length_std >= 0
