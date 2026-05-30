from typing import Optional


LEVEL_SCORES = {
    "c-level": 30,
    "c_suite": 30,
    "vp": 25,
    "director": 20,
    "partner": 25,
    "owner": 20,
    "below director": 5,
    "unknown": 0,
}

FUNCTION_EXACT_BONUS = 25
FUNCTION_ADJACENT_BONUS = 15
INDUSTRY_CORE_MAX = 20
EMAIL_BONUS = 10
LINKEDIN_BONUS = 5
HQ_CONFIRMED_BONUS = 10

ADJACENT_FUNCTIONS = {
    "it": ["digital transformation", "technology", "systems", "infrastructure"],
    "digital transformation": ["it", "innovation", "technology", "digitalization"],
    "product": ["npd", "product development", "product management", "r&d"],
    "r&d": ["research", "innovation", "product development", "npd", "quality"],
    "innovation": ["r&d", "digital transformation", "strategy", "product"],
    "strategy": ["innovation", "business development", "transformation"],
    "quality": ["compliance", "regulatory", "r&d", "operations"],
    "compliance": ["quality", "regulatory", "legal", "risk"],
    "sourcing": ["procurement", "supply chain", "operations", "npd"],
    "npd": ["product", "r&d", "innovation", "sourcing"],
}


def _normalize_level(level_str: str) -> str:
    if not level_str:
        return "unknown"
    l = level_str.lower().strip()
    if l in LEVEL_SCORES:
        return l
    if "c-level" in l or "c_suite" in l or l.startswith("c") and "level" in l:
        return "c-level"
    if "vp" in l or "vice president" in l:
        return "vp"
    if "director" in l or "head of" in l:
        return "director"
    return "unknown"


def score_contact(contact: dict, company: dict, qualification: dict,
                  requirements: Optional[dict] = None) -> int:
    score = 0

    # Level score
    level = qualification.get("level", contact.get("seniority", "unknown"))
    normalized_level = _normalize_level(level)
    score += LEVEL_SCORES.get(normalized_level, 0)

    # Function match
    functions_found = [f.lower() for f in qualification.get("functions_found", [])]
    target_functions = [f.lower() for f in (requirements or {}).get("job_functions", [])]

    if qualification.get("function_match") and functions_found:
        is_exact = any(ff in target_functions for ff in functions_found)
        if is_exact:
            score += FUNCTION_EXACT_BONUS
        else:
            is_adjacent = False
            for ff in functions_found:
                adjacents = ADJACENT_FUNCTIONS.get(ff, [])
                if any(t in adjacents or t in ff or ff in t for t in target_functions):
                    is_adjacent = True
                    break
            if is_adjacent:
                score += FUNCTION_ADJACENT_BONUS

    # Industry confidence score
    industry_verdict = company.get("industry_verdict", "UNCLEAR")
    industry_confidence = float(company.get("industry_confidence", 0.5) or 0.5)
    if industry_verdict == "CORE":
        score += int(INDUSTRY_CORE_MAX * industry_confidence)
    elif industry_verdict == "MIXED":
        score += int((INDUSTRY_CORE_MAX * 0.5) * industry_confidence)

    # Email availability
    if contact.get("email"):
        score += EMAIL_BONUS

    # LinkedIn
    if contact.get("linkedin_url"):
        score += LINKEDIN_BONUS

    # HQ confirmed
    target_geos = [g.lower() for g in (requirements or {}).get("geo", [])]
    hq_country = (company.get("hq_country") or "").lower()
    if hq_country and any(geo in hq_country or hq_country in geo for geo in target_geos):
        score += HQ_CONFIRMED_BONUS

    return min(score, 100)
