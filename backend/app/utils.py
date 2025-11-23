def build_clickhouse_filter_query(
    filters, 
    candidate_ids=None, 
    limit=50, 
    offset=0,
    sort_by="created_at",
    sort_order="desc"
):
    """
    Build parameterized WHERE clause from FilterModel to prevent SQL injection.
    Returns a tuple of (sql_query, params_dict)
    
    Args:
        filters: FilterModel with search criteria
        candidate_ids: Optional list of IDs from RediSearch
        limit: Number of results to return
        offset: Offset for pagination
        sort_by: Column to sort by
        sort_order: 'asc' or 'desc'
    """
    where_clauses = []
    params = {}
    
    if filters.industry:
        where_clauses.append("industry IN %(industry)s")
        params['industry'] = filters.industry
    
    if filters.country:
        where_clauses.append("country IN %(country)s")
        params['country'] = filters.country
    
    if filters.title:
        where_clauses.append("title IN %(title)s")
        params['title'] = filters.title
    
    if filters.seniority:
        where_clauses.append("seniority IN %(seniority)s")
        params['seniority'] = filters.seniority
    
    if filters.department:
        where_clauses.append("department IN %(department)s")
        params['department'] = filters.department
    
    if filters.employees_range:
        where_clauses.append("employees_range IN %(employees_range)s")
        params['employees_range'] = filters.employees_range
    
    if filters.revenue_range:
        where_clauses.append("revenue_range IN %(revenue_range)s")
        params['revenue_range'] = filters.revenue_range
    
    if filters.funding_stage:
        where_clauses.append("funding_stage IN %(funding_stage)s")
        params['funding_stage'] = filters.funding_stage
    
    if filters.email_status:
        where_clauses.append("email_status IN %(email_status)s")
        params['email_status'] = filters.email_status
    
    if filters.domain:
        where_clauses.append("domain = %(domain)s")
        params['domain'] = filters.domain
    
    # Array filters - use hasAny for ClickHouse array columns
    if filters.technologies:
        where_clauses.append("hasAny(technologies, %(technologies)s)")
        params['technologies'] = filters.technologies
    
    if filters.keywords_filter:
        where_clauses.append("hasAny(keywords, %(keywords_filter)s)")
        params['keywords_filter'] = filters.keywords_filter
    
    # candidate_ids handling
    if candidate_ids:
        # limit candidate list to avoid huge INs; in production create temporary table or use join
        cand_slice = [int(i) for i in candidate_ids[:10000]]
        where_clauses.append("id IN %(candidate_ids)s")
        params['candidate_ids'] = cand_slice

    where = " AND ".join(where_clauses) if where_clauses else "1=1"
    
    # Validate sort column to prevent SQL injection
    allowed_sort_columns = [
        'id', 'created_at', 'company_name', 'full_name', 'title', 
        'email', 'country', 'industry', 'employees_range'
    ]
    if sort_by not in allowed_sort_columns:
        sort_by = 'created_at'
    
    # Validate sort order
    sort_order = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
    
    sql = f"""
        SELECT id, created_at, company_name, domain, first_name, last_name, 
               full_name, title, seniority, department, email, email_status, 
               country, city, industry, employees_range, revenue_range, 
               technologies, keywords
        FROM leads_db.leads_main
        WHERE {where}
        ORDER BY {sort_by} {sort_order}
        LIMIT {limit}
        OFFSET {offset}
    """
    
    return sql, params

