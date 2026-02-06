# Voice Summarizer

A FastAPI backend that analyzes author voice/style in text and generates voice-preserving summaries. Supports both Groq (primary) and Ollama (secondary) as LLM providers.

## Features

- **Voice Analysis**: Extract style patterns from text (sentence length, hedging, formality, jargon density)
- **Voice-Preserving Summarization**: Generate summaries that match the original author's writing style
- **Multiple Input Formats**: Accept both plain text and PDF uploads
- **Dual LLM Support**: Use Groq API (fast, cloud-based) or Ollama (local, private)

## Setup

### Prerequisites

- Python 3.11+
- Groq API key (get one at https://console.groq.com)
- (Optional) Ollama installed locally for offline use

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd text-voice

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
make install
# Or: pip install -r requirements.txt

# Copy environment template and configure
cp .env.example .env
# Edit .env with your Groq API key
```

### Configuration

Edit `.env` with your settings:

```env
# LLM Provider (groq or ollama)
LLM_PROVIDER=groq

# Groq Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-70b-versatile

# Ollama Configuration (if using Ollama)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:70b
```

## Running the Server

```bash
make run
# Or: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at http://localhost:8000

- API docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

### Health Check

```bash
curl http://localhost:8000/api/v1/health
```

Response:
```json
{
  "status": "ok",
  "llm_provider": "groq",
  "llm_status": "healthy",
  "llm_model": "llama-3.1-70b-versatile"
}
```

### Analyze Voice (Text)

```bash
curl -X POST http://localhost:8000/api/v1/analyze-voice \
  -H "Content-Type: application/json" \
  -d '{"text": "The methodology employed in this study was designed to systematically investigate the phenomenon. Results suggest a potential correlation."}'
```

Response:
```json
{
  "voice_profile": {
    "sentence_length_avg": 12.5,
    "sentence_length_std": 3.54,
    "hedging_score": 0.5,
    "formality_score": 0.72,
    "jargon_density": 0.15,
    "passive_voice_ratio": 0.5,
    "contraction_ratio": 0.0
  },
  "word_count": 25,
  "sentence_count": 2
}
```

### Analyze Voice (PDF Upload)

```bash
curl -X POST http://localhost:8000/api/v1/analyze-voice/upload \
  -F "file=@paper.pdf"
```

### Summarize (Text)

```bash
curl -X POST http://localhost:8000/api/v1/summarize \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Your long text to summarize goes here...",
    "length": "medium",
    "technicality": 3,
    "preserve_voice": true
  }'
```

Parameters:
- `length`: "short" (~50-100 words), "medium" (~150-250 words), "long" (~300-500 words)
- `technicality`: 1 (general audience) to 5 (expert audience)
- `preserve_voice`: true to maintain author's writing style

Response:
```json
{
  "summary": "Generated summary text...",
  "original_word_count": 500,
  "summary_word_count": 150,
  "compression_ratio": 0.3,
  "voice_metrics": {
    "sentence_length_avg": 15.2,
    "hedging_score": 0.25,
    "formality_score": 0.65,
    "jargon_density": 0.1,
    "passive_voice_ratio": 0.2,
    "contraction_ratio": 0.05
  }
}
```

### Summarize (PDF Upload)

```bash
curl -X POST "http://localhost:8000/api/v1/summarize/upload?length=medium&technicality=3&preserve_voice=true" \
  -F "file=@paper.pdf"
```

## Development

### Code Formatting

The project uses Ruff for linting and formatting with tabs:

```bash
# Format code
make format

# Check for linting errors
make lint

# Auto-fix linting errors
make lint-fix
```

### Running Tests

```bash
make test
# Or: pytest
```

### Project Structure

```
app/
├── main.py              # FastAPI application entry
├── api/
│   └── routes.py        # API endpoints
├── services/
│   ├── llm_client.py    # LLM integration (Groq + Ollama)
│   ├── pdf_parser.py    # PDF text extraction
│   ├── voice_analyzer.py # Voice/style analysis
│   └── summarizer.py    # Summary generation
├── models/
│   ├── schemas.py       # Pydantic models
│   └── settings.py      # Configuration
└── utils/
    └── text_processing.py
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_PROVIDER` | LLM provider to use | `groq` |
| `GROQ_API_KEY` | Groq API key | (required for Groq) |
| `GROQ_MODEL` | Groq model name | `llama-3.1-70b-versatile` |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Ollama model name | `llama3.1:70b` |
| `API_HOST` | API server host | `0.0.0.0` |
| `API_PORT` | API server port | `8000` |
| `DEBUG` | Enable debug mode | `true` |
| `MAX_FILE_SIZE_MB` | Max upload file size | `10` |

## Using Ollama

To use Ollama instead of Groq:

1. Install Ollama: https://ollama.ai
2. Pull a model: `ollama pull llama3.1:70b`
3. Set `LLM_PROVIDER=ollama` in `.env`
4. Start the server: `make run`
