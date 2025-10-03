import os
from dataclasses import dataclass

# Separate module-level defaults for Rakuten settings
RAKUTEN_AI_BASE_URL_DEFAULT = "https://stg-en-it.azure-api.net/openai/v1/"
RAKUTEN_AI_GATEWAY_KEY_DEFAULT = "raik-a1be9d2f8"
RAKUTEN_AI_MODEL_DEFAULT = "gpt-4o-mini"


@dataclass
class Config:
	"""Configuration for the RAG assistant and Flask app."""

	# Rakuten gateway/OpenAI-compatible settings. Defaults come from separate variables above.
	RAKUTEN_AI_BASE_URL: str = os.getenv(
		"RAKUTEN_AI_BASE_URL",
		RAKUTEN_AI_BASE_URL_DEFAULT,
	)
	RAKUTEN_AI_GATEWAY_KEY: str = os.getenv(
		"RAKUTEN_AI_GATEWAY_KEY",
		RAKUTEN_AI_GATEWAY_KEY_DEFAULT,
	)
	RAKUTEN_AI_MODEL: str = os.getenv("RAKUTEN_AI_MODEL", RAKUTEN_AI_MODEL_DEFAULT)

	# Path to knowledge base directory containing Excel files
	KNOWLEDGE_BASE_DIR: str = os.getenv(
		"KNOWLEDGE_BASE_DIR",
		os.path.abspath(
			os.path.join(
				os.path.dirname(__file__),
				"knowledge-base",
			)
		),
	)

	# Retrieval settings
	MAX_EXCEL_ROWS_PER_SHEET: int = int(os.getenv("MAX_EXCEL_ROWS_PER_SHEET", "500000"))
	MAX_CONTEXT_CHUNKS: int = int(os.getenv("MAX_CONTEXT_CHUNKS", "8"))
	TOP_K_RETRIEVAL: int = int(os.getenv("TOP_K_RETRIEVAL", "8"))


config = Config()
