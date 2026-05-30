import io
from typing import Optional

import openpyxl

from pipeline.llm import claude_json


def _sheet_to_text(sheet) -> str:
    lines = []
    for row in sheet.iter_rows(values_only=True):
        cells = [str(c) if c is not None else "" for c in row]
        line = "\t".join(cells).strip()
        if line.replace("\t", ""):
            lines.append(line)
    return "\n".join(lines)


def parse_brief(excel_bytes: bytes, claude_key: Optional[str] = None) -> dict:
    wb = openpyxl.load_workbook(io.BytesIO(excel_bytes), data_only=True)

    info_text = ""
    sup_text = ""

    for name in wb.sheetnames:
        sheet = wb[name]
        text = _sheet_to_text(sheet)
        if name.lower() in ("info", "brief", "main", "criteria"):
            info_text = text
        elif name.lower() in ("sup", "suppress", "exclusions", "exclude"):
            sup_text = text

    if not info_text and wb.sheetnames:
        info_text = _sheet_to_text(wb[wb.sheetnames[0]])
    if not sup_text and len(wb.sheetnames) > 1:
        sup_text = _sheet_to_text(wb[wb.sheetnames[1]])

    prompt = f"""You are a data extraction assistant. Read this brief document and extract all search criteria.

=== BRIEF (info sheet) ===
{info_text}

=== SUPPRESSION LIST (sup sheet) ===
{sup_text}

Extract and return a JSON object with EXACTLY these fields:
{{
  "geo": ["Italy"],
  "hq_required": true,
  "industry": ["Cosmetics", "Personal Care", "Fragrances"],
  "industry_strict": true,
  "revenue_min": 250000000,
  "job_levels": ["Director", "VP", "C-Level"],
  "job_functions": ["Product", "Strategy", "IT", "Digital Transformation", "Innovation", "R&D", "Quality", "Compliance", "Sourcing", "NPD"],
  "keywords": [],
  "limit_per_company": 2,
  "target_count": 30,
  "deadline": null,
  "exclude_companies": ["Company A", "Company B"]
}}

Rules:
- geo: list of country names from brief
- hq_required: true if brief says "HQ in country"
- industry: list of target industries
- industry_strict: true if brief says "only" or "профильные"
- revenue_min: minimum revenue as number (e.g. 250000000 for $250M+)
- job_levels: target seniority levels
- job_functions: target functional areas
- exclude_companies: ALL company names from the sup sheet, normalized (remove Ltd, SpA, SAS, B.V., Inc etc.)
- Return ONLY valid JSON, no markdown, no explanation."""

    result = claude_json(prompt, claude_key, max_tokens=2048)

    defaults = {
        "geo": [],
        "hq_required": True,
        "industry": [],
        "industry_strict": True,
        "revenue_min": None,
        "job_levels": ["Director", "VP", "C-Level"],
        "job_functions": [],
        "keywords": [],
        "limit_per_company": 2,
        "target_count": 30,
        "deadline": None,
        "exclude_companies": [],
    }
    for k, v in defaults.items():
        result.setdefault(k, v)

    return result
