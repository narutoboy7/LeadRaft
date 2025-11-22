def build_clickhouse_filter_query(filters, candidate_ids=None, limit=50):
    """
    Build WHERE clause from FilterModel (very simple)
    """
    where_clauses = []
    if filters.industry:
        industries = ",".join([f"'{i}'" for i in filters.industry])
        where_clauses.append(f"industry IN ({industries})")
    if filters.country:
        cs = ",".join([f"'{c}'" for c in filters.country])
        where_clauses.append(f"country IN ({cs})")
    if filters.title:
        ts = ",".join([f"'{t}'" for t in filters.title])
        where_clauses.append(f"title IN ({ts})")
    if filters.seniority:
        ss = ",".join([f"'{s}'" for s in filters.seniority])
        where_clauses.append(f"seniority IN ({ss})")
    if filters.employees_range:
        ers = ",".join([f"'{er}'" for er in filters.employees_range])
        where_clauses.append(f"employees_range IN ({ers})")
    if filters.email_status:
        es = ",".join([f"'{e}'" for e in filters.email_status])
        where_clauses.append(f"email_status IN ({es})")
    if filters.domain:
        where_clauses.append(f"domain = '{filters.domain}'")
    # candidate_ids handling
    if candidate_ids:
        # limit candidate list to avoid huge INs; in production create temporary table or use join
        cand_slice = candidate_ids[:10000]
        ids_csv = ",".join([str(int(i)) for i in cand_slice])
        where_clauses.append(f"id IN ({ids_csv})")

    where = " AND ".join(where_clauses) if where_clauses else "1=1"
    sql = f"SELECT id, created_at, company_name, domain, first_name, last_name, full_name, title, seniority, department, email, email_status, country, city, industry, employees_range, revenue_range, technologies, keywords FROM leads_db.leads_main WHERE {where} ORDER BY created_at DESC LIMIT {limit}"
    return sql
