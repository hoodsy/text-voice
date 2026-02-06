from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestHealthEndpoint:
	def test_health_returns_ok(self):
		with patch("app.api.routes.get_llm_client") as mock_get_client:
			mock_client = MagicMock()
			mock_client.health_check.return_value = True
			mock_client.get_model_name.return_value = "test-model"
			mock_get_client.return_value = mock_client

			response = client.get("/api/v1/health")

			assert response.status_code == 200
			data = response.json()
			assert data["status"] == "ok"
			assert "llm_provider" in data
			assert data["llm_status"] == "healthy"


class TestAnalyzeVoiceEndpoint:
	def test_analyze_voice_success(self):
		response = client.post(
			"/api/v1/analyze-voice",
			json={"text": "This is a sample text for analysis. It has multiple sentences."},
		)

		assert response.status_code == 200
		data = response.json()
		assert "voice_profile" in data
		assert "word_count" in data
		assert "sentence_count" in data
		assert data["word_count"] > 0

	def test_analyze_voice_empty_text(self):
		response = client.post("/api/v1/analyze-voice", json={"text": ""})

		assert response.status_code == 422  # Validation error

	def test_analyze_voice_whitespace_only(self):
		response = client.post("/api/v1/analyze-voice", json={"text": "   \n\t   "})

		assert response.status_code == 400

	def test_analyze_voice_returns_metrics(self):
		response = client.post(
			"/api/v1/analyze-voice",
			json={
				"text": "The methodology was employed systematically. Results were analyzed carefully. Data was collected properly."
			},
		)

		assert response.status_code == 200
		profile = response.json()["voice_profile"]

		assert "sentence_length_avg" in profile
		assert "hedging_score" in profile
		assert "formality_score" in profile
		assert "jargon_density" in profile
		assert "passive_voice_ratio" in profile
		assert "contraction_ratio" in profile


class TestSummarizeEndpoint:
	def test_summarize_success(self):
		with patch("app.api.routes.get_llm_client") as mock_get_client:
			mock_client = MagicMock()
			mock_client.generate.return_value = "This is a summary of the text."
			mock_get_client.return_value = mock_client

			response = client.post(
				"/api/v1/summarize",
				json={
					"text": "This is a long text that needs to be summarized. " * 10,
					"length": "short",
					"technicality": 3,
				},
			)

			assert response.status_code == 200
			data = response.json()
			assert "summary" in data
			assert "original_word_count" in data
			assert "summary_word_count" in data
			assert "compression_ratio" in data

	def test_summarize_with_voice_preservation(self):
		with patch("app.api.routes.get_llm_client") as mock_get_client:
			mock_client = MagicMock()
			mock_client.generate.return_value = "Summary with voice preservation."
			mock_get_client.return_value = mock_client

			response = client.post(
				"/api/v1/summarize",
				json={
					"text": "This is text to summarize. " * 10,
					"preserve_voice": True,
				},
			)

			assert response.status_code == 200
			data = response.json()
			assert data["voice_metrics"] is not None

	def test_summarize_without_voice_preservation(self):
		with patch("app.api.routes.get_llm_client") as mock_get_client:
			mock_client = MagicMock()
			mock_client.generate.return_value = "Summary without voice preservation."
			mock_get_client.return_value = mock_client

			response = client.post(
				"/api/v1/summarize",
				json={
					"text": "This is text to summarize. " * 10,
					"preserve_voice": False,
				},
			)

			assert response.status_code == 200
			data = response.json()
			assert data["voice_metrics"] is None

	def test_summarize_empty_text(self):
		response = client.post("/api/v1/summarize", json={"text": ""})

		assert response.status_code == 422

	def test_summarize_invalid_technicality(self):
		response = client.post(
			"/api/v1/summarize",
			json={"text": "Some text here.", "technicality": 10},
		)

		assert response.status_code == 422


class TestRootEndpoint:
	def test_root_returns_api_info(self):
		response = client.get("/")

		assert response.status_code == 200
		data = response.json()
		assert "name" in data
		assert "version" in data
		assert "docs" in data
