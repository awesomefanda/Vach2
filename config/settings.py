"""
Configuration management for Vach
Loads settings from environment variables with sensible defaults
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Create directories
for directory in [DATA_DIR, LOG_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_PATH = os.getenv("DATABASE_PATH", str(DATA_DIR / "vach.db"))

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR_PATH = os.getenv("LOG_DIR", str(LOG_DIR))

# Scraping
MAX_ARTICLES_PER_SOURCE = int(os.getenv("MAX_ARTICLES_PER_SOURCE", "100"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
RETRY_ATTEMPTS = int(os.getenv("RETRY_ATTEMPTS", "3"))
RATE_LIMIT_DELAY = int(os.getenv("RATE_LIMIT_DELAY", "2"))

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

# LLM
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4000"))
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))

# Target Location
TARGET_CITY = os.getenv("TARGET_CITY", "San Jose")
TARGET_STATE = os.getenv("TARGET_STATE", "California")

# RSS Feeds
RSS_FEEDS = os.getenv(
    "RSS_FEEDS",
    "https://www.mercurynews.com/feed/,https://sanjosespotlight.com/feed/"
).split(",")

# Project keywords
PROJECT_KEYWORDS = os.getenv(
    "PROJECT_KEYWORDS",
    "project,construction,announced,approved,housing,development"
).split(",")

# Project types (used by the UI for filter options)
PROJECT_TYPES = [
    t.strip()
    for t in os.getenv(
        "PROJECT_TYPES",
        "transportation,housing,parks,utilities,education,healthcare,commercial"
    ).split(",")
]
