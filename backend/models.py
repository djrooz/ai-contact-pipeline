from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


class BriefRequirements(BaseModel):
    geo: list[str] = []
    hq_required: bool = True
    industry: list[str] = []
    industry_strict: bool = True
    revenue_min: Optional[float] = None
    job_levels: list[str] = []
    job_functions: list[str] = []
    keywords: list[str] = []
    limit_per_company: int = 2
    target_count: int = 30
    deadline: Optional[str] = None
    exclude_companies: list[str] = []


class CompanyResult(BaseModel):
    name: str
    domain: Optional[str] = None
    linkedin_url: Optional[str] = None
    description: Optional[str] = None
    employee_count: Optional[int] = None
    estimated_revenue: Optional[str] = None
    hq_country: Optional[str] = None
    apollo_id: Optional[str] = None
    industry_verdict: Optional[str] = None
    industry_confidence: Optional[float] = None
    industry_reason: Optional[str] = None
    core_business: Optional[str] = None


class ContactResult(BaseModel):
    name: str
    title: str
    email: Optional[str] = None
    linkedin_url: Optional[str] = None
    company_name: str
    seniority: Optional[str] = None
    departments: list[str] = []
    apollo_id: Optional[str] = None
    qualification: Optional[dict] = None
    score: int = 0
    audit_card: Optional[dict] = None
    include: bool = True


class JobStatus(BaseModel):
    job_id: str
    status: str
    stage: Optional[str] = None
    progress: int = 0
    message: Optional[str] = None
    error: Optional[str] = None
    created_at: Optional[datetime] = None


class UploadResponse(BaseModel):
    job_id: str
    filename: str
    message: str


class RunRequest(BaseModel):
    job_id: str
    claude_key: Optional[str] = None
    apollo_key: Optional[str] = None
    proxycurl_key: Optional[str] = None


class ValidateKeyRequest(BaseModel):
    claude_key: Optional[str] = None
    apollo_key: Optional[str] = None
    proxycurl_key: Optional[str] = None


class PipelineUpdate(BaseModel):
    stage: str
    progress: int
    message: str
    result: Optional[dict] = None
