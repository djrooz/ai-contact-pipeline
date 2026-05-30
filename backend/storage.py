import json
import uuid
from datetime import datetime
from typing import Optional

try:
    from supabase import create_client, Client
    SUPABASE_AVAILABLE = True
except ImportError:
    SUPABASE_AVAILABLE = False

from config import SUPABASE_URL, SUPABASE_KEY

# In-memory fallback store when Supabase is not configured
_memory_store: dict = {
    "briefs": {},
    "companies_cache": {},
    "contacts": {},
}

_supabase_client: Optional[object] = None


def get_supabase() -> Optional[object]:
    global _supabase_client
    if _supabase_client:
        return _supabase_client
    if SUPABASE_AVAILABLE and SUPABASE_URL and SUPABASE_KEY:
        try:
            _supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
            return _supabase_client
        except Exception:
            pass
    return None


def save_brief(brief_id: str, filename: str, requirements: dict, sup_list: list) -> str:
    db = get_supabase()
    if db:
        try:
            db.table("briefs").insert({
                "id": brief_id,
                "filename": filename,
                "requirements": requirements,
                "sup_list": sup_list,
                "status": "pending",
                "created_at": datetime.utcnow().isoformat(),
            }).execute()
            return brief_id
        except Exception as e:
            print(f"Supabase save_brief error: {e}")

    _memory_store["briefs"][brief_id] = {
        "id": brief_id,
        "filename": filename,
        "requirements": requirements,
        "sup_list": sup_list,
        "status": "pending",
        "created_at": datetime.utcnow().isoformat(),
        "contacts": [],
    }
    return brief_id


def update_brief_status(brief_id: str, status: str) -> None:
    db = get_supabase()
    if db:
        try:
            db.table("briefs").update({"status": status}).eq("id", brief_id).execute()
            return
        except Exception as e:
            print(f"Supabase update_brief_status error: {e}")

    if brief_id in _memory_store["briefs"]:
        _memory_store["briefs"][brief_id]["status"] = status


def get_brief(brief_id: str) -> Optional[dict]:
    db = get_supabase()
    if db:
        try:
            res = db.table("briefs").select("*").eq("id", brief_id).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            print(f"Supabase get_brief error: {e}")

    return _memory_store["briefs"].get(brief_id)


def get_cached_industry(domain: str) -> Optional[dict]:
    db = get_supabase()
    if db:
        try:
            res = db.table("companies_cache").select("*").eq("domain", domain).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            print(f"Supabase get_cached_industry error: {e}")

    return _memory_store["companies_cache"].get(domain)


def save_industry_cache(domain: str, name: str, verdict: str,
                        confidence: float, reason: str) -> None:
    db = get_supabase()
    record = {
        "domain": domain,
        "name": name,
        "industry_verdict": verdict,
        "industry_confidence": confidence,
        "industry_reason": reason,
        "validated_at": datetime.utcnow().isoformat(),
    }
    if db:
        try:
            db.table("companies_cache").upsert(record).execute()
            return
        except Exception as e:
            print(f"Supabase save_industry_cache error: {e}")

    _memory_store["companies_cache"][domain] = record


def save_contacts(brief_id: str, contacts: list) -> None:
    db = get_supabase()
    if db:
        try:
            rows = []
            for c in contacts:
                rows.append({
                    "id": str(uuid.uuid4()),
                    "brief_id": brief_id,
                    "company_name": c.get("company_name"),
                    "contact_name": c.get("name"),
                    "title": c.get("title"),
                    "email": c.get("email"),
                    "linkedin_url": c.get("linkedin_url"),
                    "score": c.get("score", 0),
                    "qualification": c.get("qualification"),
                    "audit_card": c.get("audit_card"),
                    "include": c.get("include", True),
                    "created_at": datetime.utcnow().isoformat(),
                })
            db.table("contacts").insert(rows).execute()
            return
        except Exception as e:
            print(f"Supabase save_contacts error: {e}")

    _memory_store["contacts"][brief_id] = contacts


def get_contacts(brief_id: str) -> list:
    db = get_supabase()
    if db:
        try:
            res = db.table("contacts").select("*").eq("brief_id", brief_id).execute()
            if res.data:
                return res.data
        except Exception as e:
            print(f"Supabase get_contacts error: {e}")

    return _memory_store["contacts"].get(brief_id, [])
