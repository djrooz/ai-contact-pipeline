import time
import requests
from typing import Optional

from config import APOLLO_BASE_URL, APOLLO_API_KEY

ITALY_COSMETICS_SEEDS = [
    {"name": "Intercos Group",                 "domain": "intercos.com"},
    {"name": "Recordati",                      "domain": "recordati.it"},
    {"name": "Aeffe",                          "domain": "aeffe.com"},
    {"name": "Salvatore Ferragamo",            "domain": "ferragamo.com"},
    {"name": "OTB Group",                      "domain": "otb.net"},
    {"name": "Davines Group",                  "domain": "davines.com"},
    {"name": "KIKO Milano",                    "domain": "kikospa.com"},
    {"name": "Bolton Group",                   "domain": "boltongroup.net"},
    {"name": "Euroitalia",                     "domain": "euroitalia.it"},
    {"name": "Coswell",                        "domain": "coswell.it"},
    {"name": "Paglieri",                       "domain": "paglieri.com"},
    {"name": "Pupa Milano",                    "domain": "pupa.it"},
    {"name": "Deborah Group",                  "domain": "deborahgroup.it"},
    {"name": "L'Erbolario",                    "domain": "lerbolario.com"},
    {"name": "Bottega Verde",                  "domain": "bottegaverde.it"},
    {"name": "Acca Kappa",                     "domain": "accakappa.com"},
    {"name": "Nesti Dante",                    "domain": "nestidante.it"},
    {"name": "Collistar",                      "domain": "collistar.it"},
    {"name": "Diego Dalla Palma",              "domain": "diegodallpalma.it"},
    {"name": "Farmaceutici Dottor Ciccarelli", "domain": "ciccarelli.it"},
]

GEO_SEED_MAP: dict[str, list[dict]] = {
    "italy": ITALY_COSMETICS_SEEDS,
}


def _enrich_seed(seed: dict, key: str) -> dict:
    """Fetch Apollo ID and metadata for a seed via /organizations/enrich."""
    domain = seed.get("domain", "")
    if not domain:
        return seed
    try:
        r = requests.get(
            f"{APOLLO_BASE_URL}/organizations/enrich",
            params={"domain": domain},
            headers={"X-Api-Key": key, "Content-Type": "application/json"},
            timeout=10,
        )
        if r.status_code == 200:
            org = r.json().get("organization") or {}
            if org.get("id"):
                seed["apollo_id"] = org["id"]
            if org.get("estimated_num_employees"):
                seed["employee_count"] = org["estimated_num_employees"]
            if org.get("annual_revenue_printed") or org.get("annual_revenue"):
                seed["estimated_revenue"] = org.get("annual_revenue_printed") or str(org.get("annual_revenue"))
            if org.get("linkedin_url"):
                seed["linkedin_url"] = org["linkedin_url"]
    except Exception as e:
        _s = lambda s: (s or "").encode("ascii", "replace").decode()
        print(f"Apollo enrich error for {_s(domain)}: {e}")
    return seed


def discover_companies(requirements: dict,
                       apollo_key: Optional[str] = None) -> list:
    key = apollo_key or APOLLO_API_KEY
    geo = requirements.get("geo", [])

    seen_domains: set = set()
    companies: list = []

    # 1. Curated seeds — enrich with Apollo to get IDs for people search
    for g in geo:
        seeds = GEO_SEED_MAP.get(g.lower(), [])
        for seed in seeds:
            d = seed.get("domain", "")
            if not d or d in seen_domains:
                continue
            seen_domains.add(d)
            entry = {
                "name": seed["name"],
                "domain": d,
                "linkedin_url": None,
                "description": None,
                "employee_count": None,
                "estimated_revenue": None,
                "hq_country": g,
                "apollo_id": None,
            }
            if key:
                entry = _enrich_seed(entry, key)
                time.sleep(0.2)
            companies.append(entry)

    if not key:
        return companies or _mock_companies(requirements)

    # 2. Apollo broad search (free tier — no industry filter, GPT handles that)
    payload: dict = {
        "page": 1,
        "per_page": 100,
        "organization_locations": geo,
    }

    try:
        response = requests.post(
            f"{APOLLO_BASE_URL}/organizations/search",
            json=payload,
            headers={
                "Content-Type": "application/json",
                "Cache-Control": "no-cache",
                "X-Api-Key": key,
            },
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()

        for org in data.get("organizations", []):
            website = org.get("website_url") or ""
            domain = (
                org.get("primary_domain")
                or website.replace("https://", "").replace("http://", "").split("/")[0]
            )
            if not domain or domain in seen_domains:
                continue
            seen_domains.add(domain)
            companies.append({
                "name": org.get("name", ""),
                "domain": domain,
                "linkedin_url": org.get("linkedin_url"),
                "description": org.get("short_description") or org.get("seo_description"),
                "employee_count": org.get("estimated_num_employees"),
                "estimated_revenue": org.get("annual_revenue_printed") or org.get("annual_revenue"),
                "hq_country": _extract_country(org),
                "apollo_id": org.get("id"),
            })

    except Exception as e:
        print(f"Apollo company discovery error: {e}")

    seeds_out = [c for c in companies if c.get("hq_country") and c.get("apollo_id") is None
                 or c.get("domain") in {s["domain"] for g in geo for s in GEO_SEED_MAP.get(g.lower(), [])}]
    apollo_out = sorted(
        [c for c in companies if c not in seeds_out],
        key=lambda x: x.get("employee_count") or 0,
        reverse=True,
    )
    return (seeds_out + apollo_out)[:120]


def _extract_country(org: dict) -> Optional[str]:
    locations = org.get("locations") or []
    if locations:
        for loc in locations:
            if loc.get("is_headquarters"):
                return loc.get("country")
        return locations[0].get("country")
    return org.get("country")


def _mock_companies(requirements: dict) -> list:
    geo = requirements.get("geo", ["Italy"])
    country = geo[0] if geo else "Italy"
    return [
        {
            "name": "Davines Group",
            "domain": "davines.com",
            "linkedin_url": "https://www.linkedin.com/company/davines",
            "description": "Professional hair care products",
            "employee_count": 1200,
            "estimated_revenue": "$500M",
            "hq_country": country,
            "apollo_id": None,
        },
        {
            "name": "Intercos Group",
            "domain": "intercos.com",
            "linkedin_url": "https://www.linkedin.com/company/intercos",
            "description": "Cosmetics and color cosmetics manufacturer",
            "employee_count": 3500,
            "estimated_revenue": "$700M",
            "hq_country": country,
            "apollo_id": None,
        },
    ]
