from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.models.settings import get_settings

settings = get_settings()

app = FastAPI(
	title="Voice Summarizer API",
	description="Analyze author voice/style and generate voice-preserving summaries",
	version="0.1.0",
	docs_url="/docs",
	redoc_url="/redoc",
)

# CORS middleware for development
app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

# Include API routes
app.include_router(router)


@app.get("/")
async def root():
	"""Root endpoint with API info."""
	return {
		"name": "Voice Summarizer API",
		"version": "0.1.0",
		"docs": "/docs",
		"health": "/api/v1/health",
	}
