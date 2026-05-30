import re
from typing import Optional

from fuzzywuzzy import fuzz

from pipeline.llm import claude_json

CORPORATE_GRAPH: dict[str, list[str]] = {
    "lvmh": ["dior beauty", "givenchy parfums", "parfums christian dior",
             "guerlain", "benefit cosmetics", "fresh beauty", "make up for ever",
             "acqua di parma", "maison margiela fragrances"],
    "kering": ["kering beauté", "gucci beauty", "bottega veneta", "yves saint laurent beauté",
               "balenciaga beauty", "alexander mcqueen fragrances"],
    "thg": ["the hut group", "acheson & acheson", "thg labs", "lookfantastic",
            "myprotein", "dermstore", "ilnp"],
    "l oreal": ["maybelline", "lancome", "garnier", "kiehl's", "urban decay",
                "ysl beauty", "giorgio armani beauty", "victor & rolf", "biotherm",
                "la roche posay", "vichy", "cerave", "it cosmetics"],
    "estee lauder": ["mac cosmetics", "clinique", "bobbi brown", "la mer",
                     "origins", "aveda", "jo malone", "bumble and bumble",
                     "too faced", "smashbox", "aerin beauty"],
    "coty": ["covergirl", "rimmel", "sally hansen", "max factor", "wella",
             "clairol", "ghd", "burberry beauty", "hugo boss fragrances",
             "davidoff cool water", "gucci fragrances"],
    "procter gamble": ["pantene", "head shoulders", "olay", "sk-ii",
                       "old spice", "secret", "herbal essences", "rejoice"],
    "unilever": ["dove", "axe", "lynx", "tresemme", "vaseline", "ponds",
                 "simple", "st ives", "love beauty planet", "rexona", "sure"],
    "henkel": ["schwarzkopf", "got2b", "syoss", "dial", "fa", "bref"],
    "beiersdorf": ["nivea", "eucerin", "la prairie", "labello", "hansaplast",
                   "tesa", "coppertone"],
}


def _normalize(name: str) -> str:
    name = name.lower()
    name = re.sub(r'\b(ltd|llc|inc|corp|sa|sas|spa|bv|nv|ag|gmbh|plc|oy|ab|as|limited|group|holding|holdings|international|int|co)\b', '', name)
    name = re.sub(r'[^a-z0-9\s]', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name


def _find_parent_in_graph(normalized: str) -> Optional[str]:
    for parent, subsidiaries in CORPORATE_GRAPH.items():
        if normalized == _normalize(parent):
            return parent
        for sub in subsidiaries:
            if normalized == _normalize(sub) or _normalize(sub) in normalized or normalized in _normalize(sub):
                return parent
    return None


def check_suppression(company_name: str, sup_list: list,
                      claude_key: Optional[str] = None) -> dict:
    normalized = _normalize(company_name)

    # 1. Exact match
    for sup in sup_list:
        sup_norm = _normalize(sup)
        if normalized == sup_norm:
            return {
                "blocked": True,
                "match": sup,
                "score": 100,
                "reason": f"Exact match with suppression list entry '{sup}'",
            }

    # 2. Corporate graph check
    parent = _find_parent_in_graph(normalized)
    if parent:
        in_sup = any(_normalize(s) == _normalize(parent) or parent in _normalize(s) for s in sup_list)
        if in_sup:
            return {
                "blocked": True,
                "match": parent,
                "score": 100,
                "reason": f"Subsidiary of suppressed parent '{parent}' (corporate graph)",
            }

    # 3. Fuzzy match
    best_score = 0
    best_match = ""
    for sup in sup_list:
        sup_norm = _normalize(sup)
        score = fuzz.token_sort_ratio(normalized, sup_norm)
        if score > best_score:
            best_score = score
            best_match = sup

    if best_score >= 85:
        return {
            "blocked": True,
            "match": best_match,
            "score": best_score,
            "reason": f"Fuzzy match {best_score}% with '{best_match}'",
        }

    # 4. Claude fallback for ambiguous cases (55-84)
    if best_score >= 55:
        try:
            prompt = f"""Is "{company_name}" the same company as, a subsidiary of, or a brand owned by "{best_match}"?
Consider aliases, parent companies, subsidiaries, and brand names.
Respond with JSON: {{"same": true/false, "reason": "brief explanation"}}
Only respond with JSON, no other text."""
            result = claude_json(prompt, claude_key)
            if result.get("same"):
                return {
                    "blocked": True,
                    "match": best_match,
                    "score": best_score,
                    "reason": f"Claude confirmed match with '{best_match}': {result.get('reason', '')}",
                }
        except Exception as e:
            print(f"Claude suppression fallback error: {e}")

    return {
        "blocked": False,
        "match": best_match if best_score >= 40 else "",
        "score": best_score,
        "reason": "Not in suppression list",
    }
