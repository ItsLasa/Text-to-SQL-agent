import os
from dotenv import load_dotenv

load_dotenv()

MYSQL_URI = os.getenv("MYSQL_URI", "")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openrouter").lower()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
LLM_MODEL = os.getenv(
    "LLM_MODEL",
    "openrouter/free" if LLM_PROVIDER == "openrouter" else "gemini-2.5-flash",
)
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
MAX_ROWS = int(os.getenv("MAX_ROWS", "100"))
QUERY_TIMEOUT_MS = int(os.getenv("QUERY_TIMEOUT_MS", "5000"))

BLOCKED_COLUMNS = {
    "email",
    "phone",
    "password",
    "password_hash",
    "ssn",
    "credit_card",
    "api_key",
}
