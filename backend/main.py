import asyncio
import io
import json
import uuid
from typing import Optional

import openpyxl
import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

import storage
from models import RunRequest, UploadResponse, ValidateKeyRequest
from pipeline import (
    audit,
    brief_parser,
    company_discovery,
    contact_finder,
    industry_validator,
    scorer,
    suppression,
    title_qualifier,
)

app = FastAPI(title="AI Contact Search Pipeline", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job state
_jobs: dict[str, dict] = {}
_job_queues: dict[str, asyncio.Queue] = {}


def _get_job(job_id: str) -> dict:
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return _jobs[job_id]


@app.post("/api/upload", response_model=UploadResponse)
async def upload_brief(file: UploadFile = File(...)):
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="File must be an Excel file (.xlsx or .xls)")

    content = await file.read()
    job_id = str(uuid.uuid4())

    _jobs[job_id] = {
        "job_id": job_id,
        "filename": file.filename,
        "excel_bytes": content,
        "status": "uploaded",
        "stage": None,
        "progress": 0,
        "message": "Brief uploaded, ready to run",
        "requirements": None,
        "results": None,
        "error": None,
    }

    return UploadResponse(
        job_id=job_id,
        filename=file.filename,
        message="Brief uploaded successfully. Call /api/run to start the pipeline.",
    )


@app.post("/api/run")
async def run_pipeline(request: RunRequest):
    job = _get_job(request.job_id)
    if job["status"] in ("running",):
        raise HTTPException(status_code=409, detail="Pipeline already running")

    job["status"] = "running"
    job["claude_key"] = request.claude_key
    job["apollo_key"] = request.apollo_key
    job["proxycurl_key"] = request.proxycurl_key

    queue: asyncio.Queue = asyncio.Queue()
    _job_queues[request.job_id] = queue

    asyncio.create_task(_run_pipeline_task(request.job_id, queue))

    return {"job_id": request.job_id, "message": "Pipeline started", "status": "running"}


@app.get("/api/status/{job_id}")
async def stream_status(job_id: str):
    _get_job(job_id)

    async def event_generator():
        queue = _job_queues.get(job_id)
        if not queue:
            job = _jobs.get(job_id, {})
            yield {
                "data": json.dumps({
                    "stage": job.get("stage"),
                    "progress": job.get("progress", 0),
                    "message": job.get("message", ""),
                    "status": job.get("status"),
                })
            }
            return

        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30.0)
                yield {"data": json.dumps(event)}
                if event.get("status") in ("completed", "failed"):
                    break
            except asyncio.TimeoutError:
                job = _jobs.get(job_id, {})
                yield {
                    "data": json.dumps({
                        "stage": job.get("stage"),
                        "progress": job.get("progress", 0),
                        "message": "Still processing...",
                        "status": job.get("status"),
                    })
                }
                if job.get("status") not in ("running",):
                    break

    return EventSourceResponse(event_generator())


@app.get("/api/results/{job_id}")
async def get_results(job_id: str):
    job = _get_job(job_id)
    if job["status"] == "running":
        raise HTTPException(status_code=202, detail="Pipeline still running")
    if job["status"] == "failed":
        raise HTTPException(status_code=500, detail=job.get("error", "Pipeline failed"))

    return {
        "job_id": job_id,
        "status": job["status"],
        "requirements": job.get("requirements"),
        "results": job.get("results", []),
        "companies_processed": job.get("companies_processed", 0),
        "companies_valid": job.get("companies_valid", 0),
        "valid_companies": job.get("valid_companies", []),
        "suppressed_companies": job.get("suppressed_companies", []),
    }


@app.get("/api/export/{job_id}")
async def export_results(job_id: str):
    job = _get_job(job_id)
    results = job.get("results", [])

    wb = openpyxl.Workbook()

    # Contacts sheet
    ws_contacts = wb.active
    ws_contacts.title = "Contacts"
    headers = [
        "Score", "Name", "Title", "Level", "Functions Matched",
        "Email", "LinkedIn", "Company", "Industry Verdict",
        "Industry Confidence", "Include", "Explanation"
    ]
    ws_contacts.append(headers)

    from openpyxl.styles import PatternFill, Font, Alignment
    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws_contacts[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for r in results:
        audit_card = r.get("audit_card") or {}
        ws_contacts.append([
            r.get("score", 0),
            r.get("name", ""),
            r.get("title", ""),
            audit_card.get("level", ""),
            ", ".join(audit_card.get("functions_matched", [])),
            r.get("email", ""),
            r.get("linkedin_url", ""),
            r.get("company_name", ""),
            audit_card.get("company_verdict", ""),
            f"{audit_card.get('company_confidence', 0):.0%}",
            "Yes" if r.get("include") else "No",
            audit_card.get("explanation", ""),
        ])

    # Audit sheet
    ws_audit = wb.create_sheet("Audit Trail")
    audit_headers = [
        "Company", "Domain", "Industry Verdict", "Confidence", "Company Reason",
        "Contact Name", "Title", "Level", "Functions Matched",
        "Qualification Reason", "Suppression Check", "Score", "Include"
    ]
    ws_audit.append(audit_headers)
    for cell in ws_audit[1]:
        cell.fill = header_fill
        cell.font = header_font

    for r in results:
        ac = r.get("audit_card") or {}
        ws_audit.append([
            ac.get("company", ""),
            ac.get("company_domain", ""),
            ac.get("company_verdict", ""),
            f"{ac.get('company_confidence', 0):.0%}",
            ac.get("company_reason", ""),
            ac.get("contact_name", ""),
            ac.get("contact_title", ""),
            ac.get("level", ""),
            ", ".join(ac.get("functions_matched", [])),
            ac.get("qualification_reason", ""),
            ac.get("suppression_check", ""),
            ac.get("score", 0),
            "Yes" if ac.get("include") else "No",
        ])

    for ws in [ws_contacts, ws_audit]:
        for col in ws.columns:
            max_len = max((len(str(cell.value or "")) for cell in col), default=0)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=contacts_{job_id[:8]}.xlsx"},
    )


@app.post("/api/validate-key")
async def validate_key(request: ValidateKeyRequest):
    results = {}

    if request.claude_key:
        try:
            from anthropic import Anthropic
            client = Anthropic(api_key=request.claude_key)
            client.models.list()
            results["claude"] = {"valid": True, "message": "Claude key is valid"}
        except Exception as e:
            results["claude"] = {"valid": False, "message": str(e)}

    if request.apollo_key:
        try:
            import requests as req
            resp = req.post(
                "https://api.apollo.io/v1/mixed_companies/search",
                json={"page": 1, "per_page": 1},
                headers={"X-Api-Key": request.apollo_key, "Content-Type": "application/json"},
                timeout=10,
            )
            if resp.status_code in (200, 422):
                results["apollo"] = {"valid": True, "message": "Apollo key is valid"}
            else:
                results["apollo"] = {"valid": False, "message": f"Status {resp.status_code}"}
        except Exception as e:
            results["apollo"] = {"valid": False, "message": str(e)}

    return results


@app.get("/api/debug/apollo")
async def debug_apollo(geo: str = "Italy", per_page: int = 5):
    """Quick Apollo test — call from browser to verify API connectivity."""
    import requests as req
    from config import APOLLO_API_KEY, APOLLO_BASE_URL
    key = APOLLO_API_KEY
    if not key:
        return {"error": "No Apollo key configured"}

    payload = {"page": 1, "per_page": per_page, "organization_locations": [geo]}
    try:
        r = req.post(f"{APOLLO_BASE_URL}/mixed_companies/search", json=payload,
                     headers={"X-Api-Key": key, "Content-Type": "application/json"}, timeout=15)
        data = r.json()
        orgs = data.get("organizations", [])
        return {
            "status": r.status_code,
            "total_entries": data.get("pagination", {}).get("total_entries"),
            "returned": len(orgs),
            "sample": [{"name": o.get("name"), "id": o.get("id"),
                        "country": o.get("country"), "employees": o.get("estimated_num_employees")}
                       for o in orgs[:5]],
        }
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/debug/people/{apollo_org_id}")
async def debug_people(apollo_org_id: str):
    """Test Apollo people search for a specific org ID."""
    import requests as req
    from config import APOLLO_API_KEY, APOLLO_BASE_URL
    key = APOLLO_API_KEY
    if not key:
        return {"error": "No Apollo key configured"}

    payload = {
        "page": 1, "per_page": 10,
        "organization_ids": [apollo_org_id],
        "person_seniorities": ["c_suite", "vp", "director"],
    }
    try:
        r = req.post(f"{APOLLO_BASE_URL}/mixed_people/search", json=payload,
                     headers={"X-Api-Key": key, "Content-Type": "application/json"}, timeout=15)
        data = r.json()
        people = data.get("people", [])
        return {
            "status": r.status_code,
            "returned": len(people),
            "people": [{"name": f"{p.get('first_name')} {p.get('last_name')}",
                        "title": p.get("title"), "seniority": p.get("seniority")}
                       for p in people],
        }
    except Exception as e:
        return {"error": str(e)}


async def _push_update(job_id: str, stage: str, progress: int, message: str,
                       result: Optional[dict] = None, status: str = "running"):
    job = _jobs.get(job_id, {})
    job["stage"] = stage
    job["progress"] = progress
    job["message"] = message
    job["status"] = status

    event = {
        "stage": stage,
        "progress": progress,
        "message": message,
        "status": status,
        "result": result,
    }

    queue = _job_queues.get(job_id)
    if queue:
        await queue.put(event)


async def _run_pipeline_task(job_id: str, queue: asyncio.Queue):
    job = _jobs[job_id]
    claude_key = job.get("claude_key")
    apollo_key = job.get("apollo_key")
    proxycurl_key = job.get("proxycurl_key")

    try:
        # Block 1: Brief Parser
        await _push_update(job_id, "brief_parser", 5, "Parsing Excel brief with AI...")
        loop = asyncio.get_event_loop()

        requirements = await loop.run_in_executor(
            None, lambda: brief_parser.parse_brief(job["excel_bytes"], claude_key)
        )
        job["requirements"] = requirements
        sup_list = requirements.get("exclude_companies", [])

        storage.save_brief(job_id, job["filename"], requirements, sup_list)
        await _push_update(job_id, "brief_parser", 12,
                           f"Brief parsed: {len(sup_list)} suppressed companies, "
                           f"target {requirements.get('target_count', 30)} contacts",
                           result={"requirements": requirements})

        # Block 2+3: Company Discovery + Suppression
        await _push_update(job_id, "company_discovery", 20, "Searching companies via Apollo.io...")

        companies_raw = await loop.run_in_executor(
            None, lambda: company_discovery.discover_companies(requirements, apollo_key)
        )
        await _push_update(job_id, "suppression", 28,
                           f"Found {len(companies_raw)} companies, applying suppression filter...")

        companies_filtered = []
        suppressed_list = []
        for company in companies_raw:
            sup_result = await loop.run_in_executor(
                None, lambda c=company: suppression.check_suppression(
                    c["name"], sup_list, claude_key
                )
            )
            if sup_result["blocked"]:
                suppressed_list.append({"name": company["name"], "reason": sup_result["reason"]})
            else:
                company["suppression_result"] = sup_result
                companies_filtered.append(company)

        job["suppressed_companies"] = suppressed_list
        await _push_update(job_id, "suppression", 35,
                           f"{len(companies_filtered)} companies after suppression "
                           f"({len(suppressed_list)} blocked)",
                           result={"suppressed": suppressed_list})

        # Block 4: Industry Validation
        await _push_update(job_id, "industry_validator", 38, "Validating industry relevance...")

        valid_companies = []
        total = len(companies_filtered)
        for i, company in enumerate(companies_filtered):
            progress = 38 + int((i / max(total, 1)) * 22)
            await _push_update(job_id, "industry_validator", progress,
                               f"Validating {company['name']} ({i+1}/{total})...")

            verdict = await loop.run_in_executor(
                None, lambda c=company: industry_validator.validate_industry(
                    c, requirements, claude_key
                )
            )
            company.update({
                "industry_verdict": verdict["verdict"],
                "industry_confidence": verdict["confidence"],
                "industry_reason": verdict["reason"],
                "core_business": verdict.get("core_business", ""),
            })

            if verdict["verdict"] in ("CORE", "MIXED"):
                valid_companies.append(company)

        job["companies_processed"] = total
        job["companies_valid"] = len(valid_companies)
        await _push_update(job_id, "industry_validator", 60,
                           f"{len(valid_companies)} industry-valid companies found",
                           result={"valid_companies": [c["name"] for c in valid_companies]})

        # Block 5+6+7+8: Contacts
        await _push_update(job_id, "contact_finder", 62, "Finding contacts...")

        all_contacts = []
        target_count = requirements.get("target_count", 30)
        limit_per_company = requirements.get("limit_per_company", 2)

        for i, company in enumerate(valid_companies):
            if len(all_contacts) >= target_count:
                break

            progress = 62 + int((i / max(len(valid_companies), 1)) * 28)
            await _push_update(job_id, "contact_finder", progress,
                               f"Processing contacts for {company['name']} ({i+1}/{len(valid_companies)})...")

            raw_contacts = await loop.run_in_executor(
                None, lambda c=company: contact_finder.find_contacts(
                    c, requirements, apollo_key, claude_key, proxycurl_key
                )
            )

            qualified_contacts = []
            for contact in raw_contacts:
                contact["suppression_result"] = company.get("suppression_result", {})

                qual = await loop.run_in_executor(
                    None, lambda ct=contact: title_qualifier.qualify_title(ct, requirements, claude_key)
                )

                if not qual.get("pass"):
                    continue

                s = scorer.score_contact(contact, company, qual, requirements)
                ac = audit.build_audit_card(contact, company, qual, s)

                contact["qualification"] = qual
                contact["score"] = s
                contact["audit_card"] = ac
                contact["include"] = ac.get("include", True)
                qualified_contacts.append(contact)

            qualified_contacts.sort(key=lambda x: x["score"], reverse=True)
            all_contacts.extend(qualified_contacts[:limit_per_company])

        all_contacts.sort(key=lambda x: x["score"], reverse=True)
        final_contacts = all_contacts[:target_count]

        job["results"] = final_contacts
        job["valid_companies"] = valid_companies
        storage.save_contacts(job_id, final_contacts)
        storage.update_brief_status(job_id, "completed")

        await _push_update(
            job_id, "completed", 100,
            f"Pipeline complete: {len(final_contacts)} contacts found",
            result={"contacts": final_contacts},
            status="completed",
        )

    except Exception as e:
        import traceback
        error_msg = f"{type(e).__name__}: {str(e)}"
        print(f"Pipeline error for job {job_id}:\n{traceback.format_exc()}")
        job["status"] = "failed"
        job["error"] = error_msg
        storage.update_brief_status(job_id, "failed")

        await _push_update(
            job_id, "error", job.get("progress", 0),
            f"Pipeline failed: {error_msg}",
            status="failed",
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
