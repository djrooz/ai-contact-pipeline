def build_audit_card(contact: dict, company: dict,
                     qualification: dict, score: int) -> dict:
    suppression_result = contact.get("suppression_result", {})
    functions_matched = qualification.get("functions_found", [])
    level = qualification.get("level", "Unknown")
    confidence = qualification.get("confidence", "low")

    include = (
        qualification.get("pass", False)
        and company.get("industry_verdict") in ("CORE", "MIXED")
        and not suppression_result.get("blocked", False)
        and score >= 40
    )

    explanation_parts = []

    if qualification.get("pass"):
        explanation_parts.append(f"{level} level matches target seniority")
    else:
        explanation_parts.append(f"Title '{contact.get('title', '')}' does not meet level/function criteria")

    if functions_matched:
        explanation_parts.append(f"Functions matched: {', '.join(functions_matched)}")
    else:
        explanation_parts.append("No target functions matched in title")

    verdict = company.get("industry_verdict", "UNCLEAR")
    ind_confidence = company.get("industry_confidence", 0)
    explanation_parts.append(
        f"Company industry: {verdict} (confidence {ind_confidence:.0%})"
    )

    if suppression_result.get("blocked"):
        explanation_parts.append(f"BLOCKED: {suppression_result.get('reason', 'In suppression list')}")

    return {
        "company": company.get("name", ""),
        "company_domain": company.get("domain", ""),
        "company_verdict": verdict,
        "company_confidence": ind_confidence,
        "company_reason": company.get("industry_reason", ""),
        "core_business": company.get("core_business", ""),
        "contact_name": contact.get("name", ""),
        "contact_title": contact.get("title", ""),
        "level": level,
        "level_confidence": confidence,
        "functions_matched": functions_matched,
        "qualification_reason": qualification.get("reason", ""),
        "suppression_check": "BLOCKED" if suppression_result.get("blocked") else "PASS",
        "suppression_detail": suppression_result.get("reason", ""),
        "score": score,
        "include": include,
        "explanation": ". ".join(explanation_parts),
    }
