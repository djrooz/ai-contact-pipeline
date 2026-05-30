import os
from dotenv import load_dotenv

try:
    load_dotenv(encoding="utf-8")
except Exception:
    try:
        load_dotenv(encoding="utf-8-sig")
    except Exception:
        pass

CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5-20251001")
APOLLO_API_KEY = os.getenv("APOLLO_API_KEY", "")
PROXYCURL_API_KEY = os.getenv("PROXYCURL_API_KEY", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

APOLLO_BASE_URL = "https://api.apollo.io/v1"
PROXYCURL_BASE_URL = "https://nubela.co/proxycurl/api"
