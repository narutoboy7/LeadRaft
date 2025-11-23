import csv, json, time, uuid, os
from datetime import datetime
from clickhouse_driver import Client
import redis

CH = Client(host=os.getenv("CLICKHOUSE_HOST","clickhouse"), 
            port=int(os.getenv("CLICKHOUSE_PORT",9000)),
            user=os.getenv("CLICKHOUSE_USER","default"),
            password=os.getenv("CLICKHOUSE_PASSWORD",""))
r = redis.Redis(host=os.getenv("REDIS_HOST","redis"), port=int(os.getenv("REDIS_PORT",6379)), decode_responses=True)

# Ensure RediSearch index exists
def ensure_redis_index():
    try:
        idx = r.ft('leads_idx')
        # try a simple call; if it fails, create index
        idx.info()
    except Exception:
        # create index
        from redis.commands.search.field import TextField, TagField
        from redis.commands.search.index_definition import IndexDefinition, IndexType
        schema = [
            TextField('full_name', weight=5.0),
            TextField('title', weight=3.0),
            TextField('company_name', weight=4.0),
            TagField('technologies'),
            TagField('keywords')
        ]
        idx_def = IndexDefinition(prefix=['lead:'], index_type=IndexType.HASH)
        r.ft('leads_idx').create_index(schema, definition=idx_def)

def bucket_employees(n):
    try:
        n = int(n)
    except:
        return 'unknown'
    if n <= 10: return '1-10'
    if n <= 50: return '11-50'
    if n <= 200: return '51-200'
    if n <= 1000: return '201-1000'
    return '1001+'

def bucket_revenue(rval):
    try:
        rv = float(rval)
    except:
        return 'unknown'
    if rv < 1e6: return '<1M'
    if rv < 1e7: return '1M-10M'
    if rv < 1e8: return '10M-100M'
    return '100M+'

def parse_enriched_date(date_str):
    """Parse enriched date with error handling"""
    if not date_str:
        return datetime(1970, 1, 1)
    try:
        return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        return datetime(1970, 1, 1)

def ingest_csv(path='/mnt/data/DataSet.csv', batch=2000):
    ensure_redis_index()
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        batch_rows = []
        batch_vendor = []
        batch_text = []
        for i, row in enumerate(reader, start=1):
            # id generation - if CSV has stable id, use that unique
            id_val = int(uuid.uuid4().int & ((1<<63)-1))
            created_at_str = row.get('person_vacuumed_at') or row.get('created_at') or time.strftime('%Y-%m-%d %H:%M:%S')
            try:
                created_at = datetime.strptime(created_at_str, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                created_at = datetime.now()
            company = row.get('company_name') or row.get('company') or ''
            domain = row.get('domain') or ''
            employees = bucket_employees(row.get('company_size') or row.get('employees') or '')
            revenue = bucket_revenue(row.get('revenue') or row.get('estimated_revenue') or '')
            techs = [t.strip() for t in (row.get('technologies') or '').split('|') if t.strip()]
            keywords = [k.strip() for k in (row.get('keywords') or '').split('|') if k.strip()]

            batch_rows.append({
                'id': id_val,
                'created_at': created_at,
                'company_name': company,
                'domain': domain,
                'first_name': row.get('person_first_name_unanalyzed') or '',
                'last_name': row.get('person_last_name_unanalyzed') or '',
                'full_name': row.get('person_name') or '',
                'title': row.get('person_title') or '',
                'seniority': row.get('person_seniority') or '',
                'department': row.get('person_department') or '',
                'email': row.get('person_email') or '',
                'email_status': row.get('person_email_verified') or 'unknown',
                'phone': row.get('person_phone') or '',
                'country': row.get('person_country') or '',
                'region': row.get('person_region') or '',
                'city': row.get('person_city') or '',
                'industry': row.get('company_industry') or '',
                'employees_range': employees,
                'revenue_range': revenue,
                'funding_stage': row.get('funding_stage') or '',
                'technologies': techs,
                'keywords': keywords,
                'source': row.get('_index') or '',
                'is_active': 1,
                'last_enriched_at': parse_enriched_date(row.get('person_vacuumed_at'))
            })

            batch_vendor.append({
                'id': id_val,
                'vendor_id': row.get('_id') or '',
                'vendor_index': row.get('_index') or '',
                'vendor_type': row.get('_type') or '',
                'raw_json': json.dumps(row),
                'created_at': created_at
            })

            batch_text.append({
                'id': id_val,
                'text_blob': (row.get('person_bio') or '')[:65000],
                'person_title_full': row.get('person_title') or '',
                'company_description': row.get('company_description') or '',
                'linkedin_url': row.get('person_linkedin_url') or '',
                'other_urls': [],
                'created_at': created_at
            })

            # index to RediSearch as HASH (fast)
            try:
                r.hset(f"lead:{id_val}", mapping={
                    'full_name': row.get('person_name') or '',
                    'title': row.get('person_title') or '',
                    'company_name': company,
                    'technologies': ",".join(techs),
                    'keywords': ",".join(keywords)
                })
            except Exception as e:
                print("Redis index error:", e)

            if len(batch_rows) >= batch:
                print("Inserting batch of size", len(batch_rows))
                print("First row:", batch_rows[0])
                CH.execute('INSERT INTO leads_db.leads_main VALUES', [tuple(d.values()) for d in batch_rows])
                CH.execute('INSERT INTO leads_db.leads_vendor VALUES', [tuple(d.values()) for d in batch_vendor])
                CH.execute('INSERT INTO leads_db.leads_text VALUES', [tuple(d.values()) for d in batch_text])
                batch_rows.clear(); batch_vendor.clear(); batch_text.clear()

        # flush remainder
        if batch_rows:
            print("Inserting remainder batch of size", len(batch_rows))
            print("First row:", batch_rows[0])
            CH.execute('INSERT INTO leads_db.leads_main VALUES', [tuple(d.values()) for d in batch_rows])
            CH.execute('INSERT INTO leads_db.leads_vendor VALUES', [tuple(d.values()) for d in batch_vendor])
            CH.execute('INSERT INTO leads_db.leads_text VALUES', [tuple(d.values()) for d in batch_text])
    print("Ingest complete")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        ingest_csv(sys.argv[1])
    else:
        ingest_csv()


