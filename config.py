"""
Central configuration. All API keys are OPTIONAL - the system degrades
gracefully and skips any source it doesn't have credentials for.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# API Keys (free tiers)
# ---------------------------------------------------------------------------
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")   # free key: console.cloud.google.com -> YouTube Data API v3

# ---------------------------------------------------------------------------
# Local LLM (Ollama) - 100% free, runs on your machine, no API costs
# Install: https://ollama.com  |  then run: ollama pull llama3.2
# ---------------------------------------------------------------------------
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# ---------------------------------------------------------------------------
# Reddit - uses public .json endpoints, NO API key / login required
# ---------------------------------------------------------------------------
REDDIT_SUBREDDITS = ["CryptoCurrency", "Bitcoin", "ethereum", "CryptoMoonShots", "defi"]
REDDIT_TIME_FILTER = "week"     # hour | day | week | month | year | all
REDDIT_LIMIT = 25

# ---------------------------------------------------------------------------
# YouTube
# ---------------------------------------------------------------------------
YOUTUBE_SEARCH_QUERIES = ["crypto news", "bitcoin", "altcoin season", "web3 explained", "crypto trading"]
YOUTUBE_MAX_RESULTS = 15

# ---------------------------------------------------------------------------
# News RSS - no key required
# ---------------------------------------------------------------------------
NEWS_RSS_FEEDS = {
    "CoinDesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "Cointelegraph": "https://cointelegraph.com/rss",
    "Decrypt": "https://decrypt.co/feed",
    "TheBlock": "https://www.theblock.co/rss.xml",
}

# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
OUTPUT_DIR = "output"
TOP_N_PER_SOURCE = 15
