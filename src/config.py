"""
config.py — Application configuration, thresholds, and constants.
"""

import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY: str = os.environ.get("GEMINI_API_KEY", "")

LLM_MODEL: str = "gemini-1.5-flash"          # stable, widely available
EMBEDDING_MODEL: str = "models/text-embedding-004"

CHROMA_DB_DIR: str = "./chroma_db"
COLLECTION_NAME: str = "support_kb"

CHUNK_SIZE: int = 500
CHUNK_OVERLAP: int = 50

TOP_K: int = 3

CONFIDENCE_THRESHOLD: float = 0.45

SENSITIVE_KEYWORDS: list = [
    "refund", "billing dispute", "legal", "lawsuit", "fraud",
    "account deletion", "data breach", "unauthorized charge",
    "demand refund", "file complaint",
]

PERSONA_TECHNICAL: str = "Technical Expert"
PERSONA_FRUSTRATED: str = "Frustrated User"
PERSONA_EXECUTIVE: str = "Business Executive"
ALL_PERSONAS: list = [PERSONA_TECHNICAL, PERSONA_FRUSTRATED, PERSONA_EXECUTIVE]

DATA_DIR: str = "./data"
