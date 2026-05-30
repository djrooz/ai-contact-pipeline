import random
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup

import storage
from pipeline.llm import claude_json

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36",
]


def _scrape_website(domain: str) -> str:
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    for path in ["", "/about", "/about-us", "/company"]:
        url = f"https://{domain}{path}"
        try:
            resp = requests.get(url, headers=headers, timeout=8, allow_redirects=True)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()
                text = soup.get_text(separator=" ", strip=True)
                text = " ".join(text.split())
                if len(text) > 200:
                    return text[:3000]
        except Exception:
            pass
        time.sleep(0.3)
    return ""


def _duckduckgo_fallback(company_name: str, industry: str) -> str:
    query = f"{company_name} {industry} company"
    url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(resp.text, "lxml")
        snippets = []
        for result in soup.select(".result__snippet")[:5]:
            snippets.append(result.get_text(strip=True))
        return " ".join(snippets)[:2000]
    except Exception:
        return ""


def validate_industry(company: dict, requirements: dict,
                      claude_key: Optional[str] = None) -> dict:
    domain = company.get("domain", "")

    if domain:
        cached = storage.get_cached_industry(domain)
        if cached:
            return {
                "verdict": cached.get("industry_verdict", "UNCLEAR"),
                "confidence": cached.get("industry_confidence", 0.5),
                "reason": cached.get("industry_reason", ""),
                "core_business": cached.get("name", ""),
                "from_cache": True,
            }

    text = ""
    if domain:
        text = _scrape_website(domain)
    if not text:
        industries = ", ".join(requirements.get("industry", ["cosmetics"]))
        text = _duckduckgo_fallback(company.get("name", ""), industries)

    description = company.get("description", "")
    if description:
        text = description + " " + text

    if not text:
        result = {
            "verdict": "UNCLEAR",
            "confidence": 0.0,
            "reason": "No website content or search results available",
            "core_business": "",
        }
        if domain:
            storage.save_industry_cache(domain, company.get("name", ""), "UNCLEAR", 0.0, result["reason"])
        return result

    target_industries = ", ".join(requirements.get("industry", ["Cosmetics", "Personal Care", "Fragrances"]))

    prompt = f"""Analyze if "{company.get('name', '')}" has {target_industries} as its core business.

Company website/search content:
{text[:2500]}

Classify the company:
- CORE = 80%+ of business is in {target_industries}
- MIXED = {target_industries} is present but not the main business
- IRRELEVANT = {target_industries} is insignificant or absent
- UNCLEAR = insufficient data to determine

Return JSON with exactly these fields:
{{
  "verdict": "CORE" | "MIXED" | "IRRELEVANT" | "UNCLEAR",
  "confidence": 0.0-1.0,
  "reason": "2-3 sentence explanation",
  "core_business": "What is the main business of this company",
  "red_flags": ["any concerns or disqualifiers"]
}}
Only return valid JSON."""

    try:
        result = claude_json(prompt, claude_key)
        result.setdefault("verdict", "UNCLEAR")
        result.setdefault("confidence", 0.5)
        result.setdefault("reason", "")
        result.setdefault("core_business", "")
        result.setdefault("red_flags", [])
    except Exception as e:
        print(f"Industry validation Claude error: {e}")
        result = {
            "verdict": "UNCLEAR",
            "confidence": 0.0,
            "reason": f"AI validation failed: {str(e)}",
            "core_business": "",
            "red_flags": [],
        }

    if domain:
        storage.save_industry_cache(
            domain,
            company.get("name", ""),
            result["verdict"],
            result["confidence"],
            result["reason"],
        )

    return result
