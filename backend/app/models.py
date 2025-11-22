from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime

class FilterModel(BaseModel):
    industry: Optional[List[str]] = None
    country: Optional[List[str]] = None
    city: Optional[List[str]] = None
    title: Optional[List[str]] = None
    seniority: Optional[List[str]] = None
    department: Optional[List[str]] = None
    employees_range: Optional[List[str]] = None
    revenue_range: Optional[List[str]] = None
    funding_stage: Optional[List[str]] = None
    technologies: Optional[List[str]] = None
    keywords: Optional[str] = None
    email_status: Optional[List[str]] = None
    domain: Optional[str] = None
    page_size: int = 50
    cursor: Optional[str] = None  # for keyset pagination

class LeadMain(BaseModel):
    id: int
    created_at: datetime
    company_name: Optional[str]
    domain: Optional[str]
    first_name: Optional[str]
    last_name: Optional[str]
    full_name: Optional[str]
    title: Optional[str]
    seniority: Optional[str]
    department: Optional[str]
    email: Optional[EmailStr]
    email_status: Optional[str]
    country: Optional[str]
    city: Optional[str]
    industry: Optional[str]
    employees_range: Optional[str]
    revenue_range: Optional[str]
    technologies: Optional[List[str]]
    keywords: Optional[List[str]]
