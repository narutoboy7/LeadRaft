from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime

class FilterModel(BaseModel):
    # Text search
    keywords: Optional[str] = None
    domain: Optional[str] = None
    
    # Categorical filters
    industry: Optional[List[str]] = None
    country: Optional[List[str]] = None
    city: Optional[List[str]] = None
    title: Optional[List[str]] = None
    seniority: Optional[List[str]] = None
    department: Optional[List[str]] = None
    email_status: Optional[List[str]] = None
    
    # Range filters
    employees_range: Optional[List[str]] = None
    revenue_range: Optional[List[str]] = None
    funding_stage: Optional[List[str]] = None
    
    # Array filters
    technologies: Optional[List[str]] = None
    keywords_filter: Optional[List[str]] = None  # For keyword tag filtering
    
    # Pagination
    page: int = 1
    page_size: int = 50
    
    # Sorting
    sort_by: Optional[str] = "created_at"
    sort_order: Optional[str] = "desc"  # 'asc' or 'desc'
    
    # Keyset pagination cursors
    cursor: Optional[str] = None  # Next page cursor
    prev_cursor: Optional[str] = None  # Previous page cursor

class LeadMain(BaseModel):
    id: int
    created_at: datetime
    company_name: Optional[str] = None
    domain: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    title: Optional[str] = None
    seniority: Optional[str] = None
    department: Optional[str] = None
    email: Optional[EmailStr] = None
    email_status: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    industry: Optional[str] = None
    employees_range: Optional[str] = None
    revenue_range: Optional[str] = None
    technologies: Optional[List[str]] = None
    keywords: Optional[List[str]] = None


class BulkExportRequest(BaseModel):
    """Request model for bulk export of selected leads"""
    lead_ids: List[int]
    format: Optional[str] = "csv"  # Future: support json, xlsx


class AutocompleteResponse(BaseModel):
    """Response model for autocomplete suggestions"""
    suggestions: List[str]
    total: int


class FacetCount(BaseModel):
    """Single facet value with count"""
    value: str
    count: int


class FacetsResponse(BaseModel):
    """Response containing all facet counts"""
    industry: List[FacetCount]
    country: List[FacetCount]
    email_status: List[FacetCount]
    seniority: List[FacetCount]
    department: List[FacetCount]
    employees_range: List[FacetCount]
    revenue_range: List[FacetCount]
    funding_stage: List[FacetCount]
    technologies: List[FacetCount]
    keywords: List[FacetCount]

