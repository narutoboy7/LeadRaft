from fastapi import APIRouter, Depends, HTTPException
from app.models import FilterModel, LeadMain
from app.db import get_clickhouse_client
from typing import List, Dict, Any
from app.search import redi_search_query
from app.utils import build_clickhouse_filter_query

router = APIRouter()

@router.post("/search")
async def search(filters: FilterModel):
    """
    Main search endpoint.
    Steps:
      - If keywords provided -> query RediSearch for candidate IDs
      - Build ClickHouse SQL from filters (and candidate IDs if any)
      - Return preview rows + job metadata
    """
    ch = get_clickhouse_client()
    # if keywords exist, get candidate IDs from RediSearch
    candidate_ids = None
    if filters.keywords:
        candidate_ids = redi_search_query(filters.keywords, filters.technologies)
    sql = build_clickhouse_filter_query(filters, candidate_ids, limit=50)
    rows = ch.execute(sql)
    return {"preview": rows, "count_estimate": None}
