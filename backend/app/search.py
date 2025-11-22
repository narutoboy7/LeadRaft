import os
import redis
from redis.commands.search.query import Query

r = redis.Redis(host=os.getenv("REDIS_HOST","redis"), port=int(os.getenv("REDIS_PORT",6379)), decode_responses=True)

def redi_search_query(keywords: str, technologies=None, limit=5000):
    """
    Query RediSearch index `leads_idx` and return candidate IDs list (strings).
    """
    # Build simple search over full_name | title | company_name
    q = f"(@full_name:{keywords} | @title:{keywords} | @company_name:{keywords})"
    if technologies:
        tech_tags = " | ".join([f"@technologies:{{{t}}}" for t in technologies])
        q = f"{q} | ({tech_tags})"
    qobj = Query(q).paging(0, limit).return_fields("id")
    try:
        res = r.ft("leads_idx").search(qobj)
        ids = [doc.id for doc in res.docs]
        return ids
    except Exception as e:
        return []
