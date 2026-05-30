from typing import Optional

from pipeline.llm import claude_json

C_LEVEL_AUTO_PASS = {
    "ceo", "chief executive officer", "chief executive",
    "coo", "chief operating officer",
    "cto", "chief technology officer",
    "cio", "chief information officer",
    "cdo", "chief digital officer",
    "cpo", "chief product officer",
    "cso", "chief strategy officer",
    "cro", "chief revenue officer",
    "cco", "chief commercial officer",
    "ccio", "cfoo",
    "executive chairman", "executive chair", "chairman",
    "managing director", "managing partner",
    "president", "co-founder", "founder",
    "general manager", "general director",
    "amministratore delegato",
    "direttore generale",
}


def _is_c_level_auto_pass(title: str) -> bool:
    t = title.lower().strip()
    for kw in C_LEVEL_AUTO_PASS:
        if kw in t:
            return True
    return False


def qualify_title(contact: dict, requirements: dict,
                  claude_key: Optional[str] = None) -> dict:
    title = contact.get("title", "")
    job_functions = requirements.get("job_functions", [])
    job_levels = requirements.get("job_levels", ["Director", "VP", "C-Level"])

    if _is_c_level_auto_pass(title):
        return {
            "pass": True,
            "level": "C-Level",
            "function_match": True,
            "functions_found": ["Strategy"],
            "confidence": "high",
            "reason": f"C-Level executive auto-qualified: '{title}'",
        }

    functions_str = ", ".join(job_functions)
    levels_str = ", ".join(job_levels)

    prompt = f"""Evaluate this job title for a B2B contact search.

Job title: "{title}"
Target functions: {functions_str}
Target levels: {levels_str}

Rules:
1. Level must be C-Level, VP (Vice President / SVP / EVP), or Director (Director / Head of / Lead)
2. Function should relate to one of the target functions (broad interpretation allowed)
3. Both level AND function must qualify to PASS

PASS examples:
  - 'VP Digital Transformation' → VP, IT+Digital, PASS
  - 'Chief Innovation Officer' → C-Level, Innovation, PASS
  - 'Head of Product Development' → Director, Product, PASS
  - 'Director of R&D' → Director, R&D, PASS
  - 'VP Strategy & Growth' → VP, Strategy, PASS
  - 'Senior Vice President IT' → VP, IT, PASS
  - 'Head of Sourcing & Procurement' → Director, Sourcing, PASS
  - 'VP Quality Assurance' → VP, Quality, PASS
  - 'Director NPD' → Director, NPD, PASS
  - 'SVP Innovation' → VP, Innovation, PASS

FAIL examples:
  - 'NPD Coordinator' → Below Director, FAIL
  - 'Marketing Manager' → Below Director + wrong function, FAIL
  - 'Sales Director' → Director but wrong function, FAIL
  - 'IT Support Specialist' → Below Director, FAIL

Return JSON:
{{
  "pass": true/false,
  "level": "C-Level" | "VP" | "Director" | "Below Director" | "Unknown",
  "function_match": true/false,
  "functions_found": ["matched function names"],
  "confidence": "high" | "medium" | "low",
  "reason": "brief explanation"
}}
Only return valid JSON."""

    try:
        result = claude_json(prompt, claude_key)
        result.setdefault("pass", False)
        result.setdefault("level", "Unknown")
        result.setdefault("function_match", False)
        result.setdefault("functions_found", [])
        result.setdefault("confidence", "low")
        result.setdefault("reason", "")
        return result
    except Exception as e:
        print(f"Title qualifier Claude error: {e}")
        return {
            "pass": False,
            "level": "Unknown",
            "function_match": False,
            "functions_found": [],
            "confidence": "low",
            "reason": f"Qualification failed: {str(e)}",
        }
