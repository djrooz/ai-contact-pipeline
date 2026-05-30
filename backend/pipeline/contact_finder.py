import random
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup

from config import APOLLO_BASE_URL, APOLLO_API_KEY, PROXYCURL_API_KEY, PROXYCURL_BASE_URL
from pipeline.llm import claude_json

SENIORITY_ORDER = ["c_suite", "partner", "owner", "vp", "director"]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15",
]

TEAM_PATHS = [
    "/en/governance", "/governance",
    "/en/leadership", "/leadership",
    "/en/management", "/management", "/management-team",
    "/en/board", "/board-of-directors", "/en/executives",
    "/en/team", "/team",
    "/en/about", "/about", "/about-us",
    "/en/chi-siamo", "/chi-siamo",
    "/en/company", "/company",
    "/la-societa", "/en/corporate",
    "/",
]


def find_contacts(company: dict, requirements: dict,
                  apollo_key: Optional[str] = None,
                  claude_key: Optional[str] = None,
                  proxycurl_key: Optional[str] = None) -> list:
    _s = lambda s: (s or "").encode("ascii", "replace").decode()

    # Attempt 1: Apollo people search (paid plans)
    akey = apollo_key or APOLLO_API_KEY
    if akey:
        contacts = _apollo_contacts(company, akey)
        if contacts:
            print(f"Apollo: {len(contacts)} contacts for {_s(company.get('name'))}")
            return contacts

    # Attempt 2: Proxycurl via LinkedIn company URL
    pkey = proxycurl_key or PROXYCURL_API_KEY
    if pkey:
        contacts = _proxycurl_contacts(company, pkey)
        if contacts:
            print(f"Proxycurl: {len(contacts)} contacts for {_s(company.get('name'))}")
            return contacts

    # Attempt 3: Scrape leadership/team page + Claude extraction
    domain = company.get("domain", "")
    if domain:
        page_text = _scrape_best_page(domain)
        if page_text:
            contacts = _extract_contacts_with_claude(page_text, company, requirements, claude_key)
            if contacts:
                print(f"Scrape: {len(contacts)} contacts for {_s(company.get('name'))}")
                return contacts

    # Attempt 4: DuckDuckGo + Wikipedia + Claude
    name = company.get("name", "")
    if name:
        search_text = _duckduckgo_people_search(name)
        if search_text:
            contacts = _extract_contacts_with_claude(search_text, company, requirements, claude_key)
            if contacts:
                print(f"DDG search: {len(contacts)} contacts for {_s(name)}")
                return contacts

    print(f"No contacts for {_s(company.get('name'))} - skipping")
    return []


# ── Apollo ────────────────────────────────────────────────────────────────────

def _apollo_contacts(company: dict, key: str) -> list:
    apollo_id = company.get("apollo_id")
    if not apollo_id:
        return []

    for endpoint, people_key in [
        ("mixed_people/search", "people"),
        ("people/search", "people"),
        ("contacts/search", "contacts"),
    ]:
        payload = {
            "page": 1,
            "per_page": 25,
            "organization_ids": [apollo_id],
            "person_seniorities": SENIORITY_ORDER,
        }
        try:
            r = requests.post(
                f"{APOLLO_BASE_URL}/{endpoint}",
                json=payload,
                headers={"X-Api-Key": key, "Content-Type": "application/json"},
                timeout=20,
            )
            if r.status_code == 403:
                continue
            r.raise_for_status()
            people = r.json().get(people_key, [])
            if people:
                return [_map_apollo_person(p, company) for p in people if p.get("title")]
        except Exception as e:
            print(f"Apollo {endpoint} error: {e}")

    return []


def _map_apollo_person(person: dict, company: dict) -> dict:
    return {
        "name": f"{person.get('first_name', '')} {person.get('last_name', '')}".strip(),
        "title": person.get("title", ""),
        "email": person.get("email") or _extract_email(person),
        "linkedin_url": person.get("linkedin_url"),
        "company_name": company.get("name", ""),
        "seniority": person.get("seniority", ""),
        "departments": person.get("departments") or [],
        "apollo_id": person.get("id"),
        "source": "apollo",
    }


def _extract_email(person: dict) -> Optional[str]:
    contact_emails = (person.get("contact") or {}).get("email_addresses") or []
    if contact_emails:
        return contact_emails[0].get("email")
    return None


# ── Proxycurl ─────────────────────────────────────────────────────────────────

def _proxycurl_contacts(company: dict, key: str) -> list:
    """Resolve domain → LinkedIn URL → fetch senior employees."""
    domain = company.get("domain", "")
    linkedin_url = company.get("linkedin_url", "")

    if not linkedin_url and domain:
        try:
            r = requests.get(
                f"{PROXYCURL_BASE_URL}/linkedin/company/resolve",
                params={"company_domain": domain, "company_name": company.get("name", "")},
                headers={"Authorization": f"Bearer {key}"},
                timeout=10,
            )
            if r.status_code == 200:
                linkedin_url = r.json().get("url", "")
        except Exception as e:
            print(f"Proxycurl resolve error for {domain}: {e}")

    if not linkedin_url:
        return []

    try:
        r = requests.get(
            f"{PROXYCURL_BASE_URL}/linkedin/company/employees/",
            params={
                "linkedin_profile_url": linkedin_url,
                "role_search": "director|vp|chief|president|head|managing|ceo|cto|coo|cio",
                "page_size": 15,
                "employment_status": "current",
            },
            headers={"Authorization": f"Bearer {key}"},
            timeout=20,
        )
        if r.status_code != 200:
            return []
        employees = r.json().get("employees", [])
        contacts = []
        for emp in employees:
            profile = emp.get("profile") or {}
            name = f"{profile.get('first_name', '')} {profile.get('last_name', '')}".strip()
            title = profile.get("occupation", "")
            if not name or not title or " " not in name:
                continue
            contacts.append({
                "name": name,
                "title": title,
                "email": None,
                "linkedin_url": emp.get("profile_url"),
                "company_name": company.get("name", ""),
                "seniority": "director",
                "departments": [],
                "apollo_id": None,
                "source": "proxycurl",
            })
        return contacts
    except Exception as e:
        print(f"Proxycurl employees error for {domain}: {e}")
        return []


# ── Web scraping ──────────────────────────────────────────────────────────────

def _scrape_best_page(domain: str) -> str:
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    best_text = ""
    best_score = 0

    for path in TEAM_PATHS:
        url = f"https://{domain}{path}"
        try:
            r = requests.get(url, headers=headers, timeout=8, allow_redirects=True)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, "lxml")
            for tag in soup(["script", "style", "nav", "footer", "head", "header"]):
                tag.decompose()
            text = soup.get_text(separator="\n", strip=True)
            text = "\n".join(line for line in text.splitlines() if line.strip())

            if len(text) < 200:
                continue

            text_lower = text.lower()
            score = sum(text_lower.count(kw) for kw in [
                "ceo", "chief", "director", "vice president", "vp ", " vp",
                "officer", "president", "head of", "managing director",
                "board", "executive", "chairman", "founder",
            ])

            if score > best_score:
                best_score = score
                best_text = text[:5000]

            if score >= 5:
                break

        except Exception:
            pass
        time.sleep(0.15)

    return best_text


def _duckduckgo_people_search(company_name: str) -> str:
    try:
        r = requests.get(
            "https://api.duckduckgo.com/",
            params={
                "q": f"{company_name} CEO management executives",
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1",
            },
            timeout=10,
            headers={"User-Agent": random.choice(USER_AGENTS)},
        )
        if r.status_code == 200:
            data = r.json()
            parts = []
            if data.get("AbstractText"):
                parts.append(data["AbstractText"])
            for topic in data.get("RelatedTopics", [])[:10]:
                if isinstance(topic, dict) and topic.get("Text"):
                    parts.append(topic["Text"])
            text = "\n".join(parts)
            if len(text) > 100:
                return text[:3000]
    except Exception as e:
        print(f"DDG API error: {e}")

    try:
        wiki_title = company_name.replace(" ", "_")
        r = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(wiki_title)}",
            timeout=8,
            headers={"User-Agent": random.choice(USER_AGENTS)},
        )
        if r.status_code == 200:
            text = r.json().get("extract", "")
            if len(text) > 100:
                return text[:3000]
    except Exception as e:
        print(f"Wikipedia API error: {e}")

    return ""


# ── Claude extraction ─────────────────────────────────────────────────────────

def _extract_contacts_with_claude(page_text: str, company: dict,
                                   requirements: dict,
                                   claude_key: Optional[str] = None) -> list:
    prompt = f"""Extract senior executives from this company webpage text.

Company: {company.get('name', '')}

Webpage text:
{page_text[:3500]}

Instructions:
- Extract ALL people who have a title suggesting Director, VP, or C-Level seniority
- Include: CEO, COO, CTO, CFO, CIO, CPO, Chairman, President, Managing Director, General Manager,
  Vice President, SVP, EVP, Director of [anything], Head of [anything]
- Do NOT invent people — only extract names and titles that are explicitly on the page
- Do NOT include: managers, coordinators, analysts, specialists, assistants
- If no qualifying people are found, return empty array []

Return ONLY a JSON array:
[
  {{
    "name": "Full Name",
    "title": "Exact Job Title as written on the page",
    "email": null,
    "linkedin_url": null,
    "seniority": "c_suite" | "vp" | "director"
  }}
]"""

    try:
        people = claude_json(prompt, claude_key, max_tokens=2048, start="[")
        if not isinstance(people, list):
            return []

        contacts = []
        for p in people:
            name = (p.get("name") or "").strip()
            title = (p.get("title") or "").strip()
            if not name or not title or len(name) < 4:
                continue
            if name.lower() in ("unknown", "n/a", "name", "person", "executive"):
                continue
            if " " not in name:
                continue
            contacts.append({
                "name": name,
                "title": title,
                "email": p.get("email"),
                "linkedin_url": p.get("linkedin_url"),
                "company_name": company.get("name", ""),
                "seniority": p.get("seniority", "director"),
                "departments": [],
                "apollo_id": None,
                "source": "web_scrape",
            })
        return contacts
    except Exception as e:
        print(f"Claude contact extraction error for {company.get('name', '')}: {e}")
        return []
