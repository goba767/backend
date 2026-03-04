import os
from dotenv import load_dotenv

load_dotenv()

# Telegram API credentials from my.telegram.org
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")

# Security
API_SECRET_KEY = os.getenv("API_SECRET_KEY", "change-me-in-production")
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

# Session cleanup interval (seconds)
SESSION_TTL = int(os.getenv("SESSION_TTL", "300"))  # 5 minutes
