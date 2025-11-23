from fastapi import APIRouter, Depends, HTTPException
from app.models import FilterModel, LeadMain
from app.db import get_clickhouse_client
from typing import List, Dict, Any
from app.search import redi_search_query
from app.utils import build_clickhouse_filter_query
from app.facets import get_facet_counts, get_search_count
from app.middleware.api_key_auth import api_key_or_jwt_auth
from app.quotas import check_search_quota, increment_quota_usage, get_quota_summary

router = APIRouter()

@router.post("/search")
async def search(
    filters: FilterModel,
    user: Dict[str, Any] = Depends(api_key_or_jwt_auth)
):
    """
    Main search endpoint with pagination and sorting support.
    
    Enforces search quota limits based on user's plan.
    
    Steps:
      - Check search quota
      - If keywords provided -> query RediSearch for candidate IDs
      - Build ClickHouse SQL from filters (and candidate IDs if any)
      - Return preview rows + metadata
      - Increment quota usage
    """
    # Check search quota (raises QuotaExceeded if over limit)
    allowed, quota_info = await check_search_quota(user["id"])
    
    ch = get_clickhouse_client()
    
    # if keywords exist, get candidate IDs from RediSearch
    candidate_ids = None
    if filters.keywords:
        candidate_ids = redi_search_query(filters.keywords, filters.technologies)
    
    # Calculate offset for pagination
    offset = (filters.page - 1) * filters.page_size if filters.page > 1 else 0
    
    # Get parameterized query with pagination
    sql, params = build_clickhouse_filter_query(
        filters, 
        candidate_ids, 
        limit=filters.page_size,
        offset=offset,
        sort_by=filters.sort_by,
        sort_order=filters.sort_order
    )
    
    # Execute with parameters
    rows = ch.execute(sql, params)
    
    # Get total count (for pagination info)
    total_count = get_search_count(filters, candidate_ids)
    
    # Increment search quota
    await increment_quota_usage(user["id"], "searches", 1)
    
    return {
        "results": rows,
        "pagination": {
            "page": filters.page,
            "page_size": filters.page_size,
            "total_count": total_count,
            "total_pages": (total_count + filters.page_size - 1) // filters.page_size
        },
        "quota": quota_info
    }


@router.get("/search/facets")
async def get_facets(
    user: Dict[str, Any] = Depends(api_key_or_jwt_auth),
    industry: str = None,
    country: str = None,
    email_status: str = None
):
    """
    Get available facet options with counts.
    Optionally filtered by current filter state.
    """
    # Build filter object from query params
    filters = None
    if industry or country or email_status:
        filters = FilterModel(
            industry=[industry] if industry else None,
            country=[country] if country else None,
            email_status=[email_status] if email_status else None
        )
    
    facets = get_facet_counts(filters)
    return {"facets": facets}


@router.post("/search/count")
async def count_results(
    filters: FilterModel,
    user: Dict[str, Any] = Depends(api_key_or_jwt_auth)
):
    """
    Estimate total count for given filters.
    Useful for export cost estimation.
    """
    candidate_ids = None
    if filters.keywords:
        candidate_ids = redi_search_query(filters.keywords, filters.technologies)
    
    count = get_search_count(filters, candidate_ids)
    
    # Calculate export cost (assuming 1 credit per lead)
    credits_needed = count
    
    return {
        "count": count,
        "credits_needed": credits_needed
    }
