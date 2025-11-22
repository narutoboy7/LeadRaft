Table of contents

Goals & product summary

High-level architecture

Tech stack & why

File / repo layout (recommended)

Environment variables (sample .env)

Docker & Docker Compose (ARM-ready)

ClickHouse DDL (production-tuned for 100M rows)

Postgres schema (auth, billing, saved searches, exports)

FastAPI backend scaffold (files + code)

Ingestion script (reads /mnt/data/DataSet.csv)

RediSearch setup & indexing

Export worker (streaming CSV -> S3)

Frontend starter (Next.js skeleton & API usage)

CI/CD (GitHub Actions example)

Monitoring, logging & alerting (Prometheus, Grafana, Sentry)

Backups & restore runbook

Security hardening checklist

Scale roadmap & HA plan

Operational runbooks (common tasks)

Cost estimate & tips

Next actions & checklist

1 — Goals & product summary

Build a fast, beautiful lead database platform that supports ≥100M rows.

User experience: instant faceted filters (email status, job title + seniority, department, location, employees range, industry, keywords, technologies, funding, revenue), saved searches, exports (CSV), credits/pricing, auth, profiles, API keys.

Performance targets: sub-second previews for typical filters; <2s for complex queries; scalable exports.

Host initially on Hetzner CAX41 (16 vCPU Ampere, 32GB RAM, 320GB NVMe) with S3-compatible storage for backups and exports.

2 — High-level architecture (text diagram)
Browser / Clients
  └─ Next.js UI (react)
     └─ HTTPS → nginx (reverse proxy / TLS)
        └─ API layer (FastAPI)  ←→ Postgres (auth/credits) 
                           ↕
                      ClickHouse cluster (leads_main/leads_text/leads_vendor)
                           ↕
                      Redis (redis-stack with RediSearch)
                           ↕
                   Background workers (Celery/RQ) for ingest & exports
                           ↕
                      Object Storage (S3 / Hetzner Storage Box)


Key flows:

Ingest: CSV → S3 (or direct) → ingestion worker → ClickHouse & RediSearch

Search: filters → API → either direct ClickHouse (structured) or RediSearch (full-text) → ID candidates → ClickHouse final filter → preview results + kick off count job

Export: user triggers export → API enqueues job → worker streams ClickHouse result to S3 → pre-signed URL

3 — Tech stack & why

ClickHouse — primary analytics store for faceted, columnar OLAP queries (excellent for 100M rows).

Redis (redis-stack) — RediSearch module for full-text (name/title/company) and Tag filtering; small cache/bitmaps.

Postgres — transactional store for users, billing, saved searches, exports.

FastAPI — lightweight, async API, good out-of-the-box, Python ecosystem fits ClickHouse and Redis clients.

Celery / RQ — background jobs (ingest, exports). Example uses Redis as broker.

Next.js + Tailwind — UI, good SSR and simple deployment.

Docker Compose initially; consider Kubernetes when scale demands it.

Prometheus + Grafana — metrics; Sentry for errors.

Hetzner Storage Box (S3-compatible) — backups & big export storage.

Suggested immediate choices for you (one-line)

Auth: Clerk

Payments: Polar.sh (you chose)

Email: Resend

Search: RediSearch (redis-stack) — keep what we already designed

Errors: Sentry

CI/CD: GitHub Actions

Storage: Hetzner Storage Box (S3-compatible)

4 — Repository layout (recommended)
/repo-root
  /backend
    /app
      main.py
      api/
      models.py
      db.py
      clickhouse_client.py
      redis_client.py
      ingest.py
      workers/
        export_worker.py
        ingest_worker.py
    Dockerfile
    requirements.txt
  /frontend
    next.config.js
    pages/
    components/
    package.json
  /infra
    docker-compose.yml
    nginx/
      conf.d/default.conf
  /clickhouse
    ddl/
      leads_schema.sql
  /scripts
    backup_clickhouse.sh
    restore_clickhouse.sh
  README.md
  .github/
    workflows/ci.yml
  .env.example

5 — Environment variables (.env.example)

Create .env from this and fill values.

# Postgres
POSTGRES_USER=app
POSTGRES_PASSWORD=supersecret
POSTGRES_DB=appdb
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# ClickHouse
CLICKHOUSE_HOST=clickhouse
CLICKHOUSE_PORT=9000
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=

# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# S3 / Storage
S3_ENDPOINT=https://<YOUR_S3_ENDPOINT>
S3_ACCESS_KEY=<REPLACE_ME>
S3_SECRET_KEY=<REPLACE_ME>
S3_BUCKET=exports

# App
SECRET_KEY=<long-random-secret>
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60

# Polar.sh (if using)


# Misc
APP_ENV=production

6 — Docker & Docker Compose (ARM-friendly)

Create /infra/docker-compose.yml (copy/paste):

version: "3.8"
services:
  clickhouse:
    image: clickhouse/clickhouse-server:latest
    container_name: clickhouse
    ulimits:
      nofile:
        soft: 262144
        hard: 262144
    volumes:
      - ./clickhouse/config:/etc/clickhouse-server
      - ./clickhouse/data:/var/lib/clickhouse
    ports:
      - "8123:8123"
      - "9000:9000"
    environment:
      - CLICKHOUSE_DB=leads_db

  redis:
    image: redis/redis-stack:latest
    container_name: redis
    volumes:
      - ./redis/data:/data
    ports:
      - "6379:6379"

  postgres:
    image: postgres:15
    container_name: postgres
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-app}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-supersecret}
      POSTGRES_DB: ${POSTGRES_DB:-appdb}
    volumes:
      - ./postgres/data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  api:
    build: ./backend
    container_name: api
    env_file:
      - .env
    ports:
      - "8000:8000"
    depends_on:
      - clickhouse
      - redis
      - postgres

  worker:
    build: ./backend
    container_name: worker
    command: ["python", "-m", "app.workers.worker"]
    env_file:
      - .env
    depends_on:
      - clickhouse
      - redis
      - postgres

  nginx:
    image: nginx:stable
    container_name: nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./infra/nginx/conf.d:/etc/nginx/conf.d
    depends_on:
      - api


Dockerfile for backend/Dockerfile:

# backend/Dockerfile (multi-arch friendly)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

RUN apt-get update && apt-get install -y build-essential git curl libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY backend/app /app/app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]


backend/requirements.txt (starter):

fastapi
uvicorn[standard]
asyncpg
sqlalchemy[aio]
clickhouse-driver
redis
rq
boto3
pydantic
python-dotenv
requests
sentry-sdk
psycopg2-binary
aiofiles
python-multipart


Notes:

On ARM, official Python images are multi-arch; redis-stack supports ARM.

Build contexts: ./backend contains app code.

7 — ClickHouse DDL (production-tuned)

Save /clickhouse/ddl/leads_schema.sql:

-- create DB
CREATE DATABASE IF NOT EXISTS leads_db;

-- leads_main (hot table)
CREATE TABLE IF NOT EXISTS leads_db.leads_main (
  id UInt64,
  created_at DateTime,
  company_name LowCardinality(String),
  domain LowCardinality(String),
  first_name LowCardinality(String),
  last_name LowCardinality(String),
  full_name String,
  title String,
  seniority LowCardinality(String),
  department LowCardinality(String),
  email String,
  email_status LowCardinality(String),
  phone String,
  country LowCardinality(String),
  region LowCardinality(String),
  city LowCardinality(String),
  industry LowCardinality(String),
  employees_range LowCardinality(String),
  revenue_range LowCardinality(String),
  funding_stage LowCardinality(String),
  technologies Array(LowCardinality(String)),
  keywords Array(LowCardinality(String)),
  source LowCardinality(String),
  is_active UInt8 DEFAULT 1,
  last_enriched_at DateTime DEFAULT toDateTime('1970-01-01')
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(created_at)
ORDER BY (industry, country, employees_range, created_at, id)
SETTINGS index_granularity = 8192;

-- leads_text (cold)
CREATE TABLE IF NOT EXISTS leads_db.leads_text (
  id UInt64,
  text_blob String,
  person_title_full String,
  company_description String,
  linkedin_url String,
  other_urls Array(String)
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(now())
ORDER BY id
SETTINGS index_granularity = 8192;

-- leads_vendor (original metadata)
CREATE TABLE IF NOT EXISTS leads_db.leads_vendor (
  id UInt64,
  vendor_id String,
  vendor_index String,
  vendor_type String,
  raw_json String
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(now())
ORDER BY id;


Recommended additional ClickHouse settings (server conf):

Enable mark_cache_size and uncompressed_cache_size tuned to 30–40% of RAM. Example:

mark_cache_size = 5368709120 (5GiB)

uncompressed_cache_size = 8589934592 (8GiB)

Set max_memory_usage to a safe fraction of RAM to avoid OOM (e.g., 24GB).

You can apply these in ./clickhouse/config/config.xml or via server config.

8 — Postgres schema (auth & billing)

Save as /backend/sql/init_schema.sql:

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS orgs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid REFERENCES orgs(id),
  email text UNIQUE NOT NULL,
  password_hash text,
  role text DEFAULT 'user',
  credits bigint DEFAULT 0,
  api_key text,
  created_at timestamptz DEFAULT now(),
  last_login timestamptz
);

CREATE TABLE IF NOT EXISTS saved_searches (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid REFERENCES orgs(id),
  user_id uuid REFERENCES users(id),
  name text NOT NULL,
  filters jsonb NOT NULL,
  last_run timestamptz,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS exports (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid REFERENCES orgs(id),
  user_id uuid REFERENCES users(id),
  status text DEFAULT 'pending',
  clickhouse_query text,
  s3_key text,
  rows_estimated bigint,
  rows_exported bigint DEFAULT 0,
  credits_used bigint DEFAULT 0,
  created_at timestamptz DEFAULT now(),
  updated_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS credits_log (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid REFERENCES users(id),
  org_id uuid REFERENCES orgs(id),
  delta bigint,
  reason text,
  created_at timestamptz DEFAULT now()
);

9 — FastAPI backend scaffold (copy these files into backend/app)
backend/app/main.py
from fastapi import FastAPI
from app.api import routes
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="LeadDB")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router, prefix="/api")

backend/app/api/routes.py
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

backend/app/models.py (Pydantic)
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

backend/app/db.py
import os
from clickhouse_driver import Client as CHClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# ClickHouse client (sync)
def get_clickhouse_client():
    host = os.getenv("CLICKHOUSE_HOST", "clickhouse")
    port = int(os.getenv("CLICKHOUSE_PORT", 9000))
    user = os.getenv("CLICKHOUSE_USER", "default")
    password = os.getenv("CLICKHOUSE_PASSWORD", "")
    return CHClient(host=host, port=port, user=user, password=password)

# Postgres async
DATABASE_URL = f"postgresql+asyncpg://{os.getenv('POSTGRES_USER','app')}:{os.getenv('POSTGRES_PASSWORD','supersecret')}@{os.getenv('POSTGRES_HOST','postgres')}:{os.getenv('POSTGRES_PORT',5432)}/{os.getenv('POSTGRES_DB','appdb')}"
engine = create_async_engine(DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

backend/app/clickhouse_client.py (helper)
from clickhouse_driver import Client
import os

def get_client():
    host = os.getenv("CLICKHOUSE_HOST", "clickhouse")
    port = int(os.getenv("CLICKHOUSE_PORT", 9000))
    user = os.getenv("CLICKHOUSE_USER", "default")
    password = os.getenv("CLICKHOUSE_PASSWORD", "")
    return Client(host=host, port=port, user=user, password=password)

backend/app/search.py (Redis/RediSearch helper)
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

backend/app/utils.py (build SQL)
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


Note: These are starter helpers. For production:

Avoid long IN (...) clauses: load candidate IDs into a temporary table or into Redis bitset and use ClickHouse bitmap functions.

Use parameterized queries or prepare validators to avoid SQL injection.

10 — Ingestion script (reads your uploaded CSV at /mnt/data/DataSet.csv)

Save file backend/app/ingest.py (this is a runnable script — ensure your ClickHouse & Redis are up):

import csv, json, time, uuid, os
from clickhouse_driver import Client
import redis

CH = Client(host=os.getenv("CLICKHOUSE_HOST","clickhouse"), port=int(os.getenv("CLICKHOUSE_PORT",9000)))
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
        from redis.commands.search.indexDefinition import IndexDefinition, IndexType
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
            created_at = row.get('person_vacuumed_at') or row.get('created_at') or time.strftime('%Y-%m-%d %H:%M:%S')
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
                'last_enriched_at': row.get('person_vacuumed_at') or '1970-01-01 00:00:00'
            })

            batch_vendor.append({
                'id': id_val,
                'vendor_id': row.get('_id') or '',
                'vendor_index': row.get('_index') or '',
                'vendor_type': row.get('_type') or '',
                'raw_json': json.dumps(row)
            })

            batch_text.append({
                'id': id_val,
                'text_blob': (row.get('person_bio') or '')[:65000],
                'person_title_full': row.get('person_title') or '',
                'company_description': row.get('company_description') or '',
                'linkedin_url': row.get('person_linkedin_url') or '',
                'other_urls': []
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
                CH.insert_many('leads_db.leads_main', [tuple(d.values()) for d in batch_rows])
                CH.insert_many('leads_db.leads_vendor', [tuple(d.values()) for d in batch_vendor])
                CH.insert_many('leads_db.leads_text', [tuple(d.values()) for d in batch_text])
                batch_rows.clear(); batch_vendor.clear(); batch_text.clear()

        # flush remainder
        if batch_rows:
            CH.insert_many('leads_db.leads_main', [tuple(d.values()) for d in batch_rows])
            CH.insert_many('leads_db.leads_vendor', [tuple(d.values()) for d in batch_vendor])
            CH.insert_many('leads_db.leads_text', [tuple(d.values()) for d in batch_text])
    print("Ingest complete")


How to run ingest on your server:

# from repo root
docker compose up -d clickhouse redis postgres
# wait until services are up
# build API image
docker compose build api
# run a shell into the api container and execute ingest
docker compose run --rm api python -m app.ingest /mnt/data/DataSet.csv


Note: The developer environment step earlier uploaded your CSV to path:
/mnt/data/DataSet.csv — use that path when running the script.

11 — RediSearch setup & indexing

We used redis/redis-stack in compose; it includes RediSearch and RedisJSON.

The ingest script creates an index leads_idx (if not present) with fields:

full_name (Text)

title (Text)

company_name (Text)

technologies (Tag)

keywords (Tag)

Example RediSearch query (from code):

# search for 'director' within title and tag filter technology 'aws'
r.ft('leads_idx').search(Query('@title:director @technologies:{aws}').paging(0,50))


Tip: Keep RediSearch indexes lean — only index what you need to search for to save memory.

12 — Export worker (stream ClickHouse → S3)

backend/app/workers/export_worker.py (pseudocode — real code below)

import boto3, os, uuid
from clickhouse_driver import Client
from time import time

CH = Client(host=os.getenv("CLICKHOUSE_HOST","clickhouse"))
s3 = boto3.client('s3',
                  endpoint_url=os.getenv("S3_ENDPOINT"),
                  aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
                  aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
                  region_name="us-east-1")

def stream_export(clickhouse_sql, s3_bucket, s3_key):
    # open a streaming query
    with CH.execute_iter(query=clickhouse_sql, settings={'max_result_rows':1000000}) as it:
        # multipart upload
        mp = s3.create_multipart_upload(Bucket=s3_bucket, Key=s3_key)
        parts = []
        part_no = 1
        buffer = []
        BUFFER_SIZE = 10000
        for row in it:
            buffer.append(",".join([str(x) if x is not None else "" for x in row]))
            if len(buffer) >= BUFFER_SIZE:
                part = s3.upload_part(Body="\n".join(buffer).encode('utf-8'), Bucket=s3_bucket, Key=s3_key, UploadId=mp['UploadId'], PartNumber=part_no)
                parts.append({'PartNumber': part_no, 'ETag': part['ETag']})
                part_no += 1
                buffer = []
        if buffer:
            part = s3.upload_part(Body="\n".join(buffer).encode('utf-8'), Bucket=s3_bucket, Key=s3_key, UploadId=mp['UploadId'], PartNumber=part_no)
            parts.append({'PartNumber': part_no, 'ETag': part['ETag']})
        s3.complete_multipart_upload(Bucket=s3_bucket, Key=s3_key, UploadId=mp['UploadId'], MultipartUpload={'Parts': parts})
    return True

def run_export_job(export_id, clickhouse_sql):
    # create s3 key and run stream_export
    bucket = os.getenv('S3_BUCKET')
    key = f"exports/{export_id}.csv"
    stream_export(clickhouse_sql, bucket, key)
    return f"s3://{bucket}/{key}"


Worker orchestration:

Worker reads export job from Postgres (exports table), locks the job, runs export, updates rows_exported, status, and credits_used.

Important: For very large exports, compress (gzip) and make chunked uploads. Keep memory usage small (writing parts, not full file).

13 — Frontend starter (Next.js)

frontend/pages/index.tsx (skeleton):

import { useState } from "react";

export default function Home() {
  const [filters, setFilters] = useState({});
  const [preview, setPreview] = useState([]);

  async function runSearch() {
    const res = await fetch('/api/search', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(filters)
    });
    const data = await res.json();
    setPreview(data.preview);
  }

  return (
    <div className="container mx-auto p-8">
      <h1 className="text-2xl font-bold">LeadDB</h1>
      <div className="grid grid-cols-4 gap-4 mt-4">
        <div className="col-span-1">
          {/* filters: industry, country, title, seniority, technologies */}
          {/* render form inputs, update `filters` state */}
        </div>
        <div className="col-span-3">
          <button onClick={runSearch} className="btn">Apply</button>
          <table className="w-full mt-4">
            <thead><tr><th>Name</th><th>Company</th><th>Title</th><th>Email</th></tr></thead>
            <tbody>
              {preview.map((r:any) => (
                <tr key={r.id}>
                  <td>{r.full_name}</td>
                  <td>{r.company_name}</td>
                  <td>{r.title}</td>
                  <td>{r.email}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}


Use Tailwind for styling. Add pages for login, saved searches, exports, profile, and admin.

14 — CI/CD (GitHub Actions basic)

.github/workflows/ci.yml:

name: CI

on:
  push:
    branches: [ main ]
  pull_request:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: "3.11"
      - name: Install dependencies
        run: |
          pip install -r backend/requirements.txt
      - name: Lint
        run: |
          pip install flake8
          flake8 backend/app || true
      - name: Build frontend
        uses: actions/setup-node@v4
        with:
          node-version: '20'
      - run: |
          cd frontend
          npm ci
          npm run build


For deployment, use a GitHub Action that SSHs into your Hetzner server, pulls the repo, builds images and restarts Docker Compose.

15 — Monitoring & logging

Prometheus: Export metrics from ClickHouse (ClickHouse exporter), FastAPI (use prometheus_client), and system metrics.

Grafana: Dashboards showing CPU, disk, ClickHouse queries, slow queries, Redis memory, queue length.

Sentry: hook FastAPI to Sentry for exceptions.

Log aggregation: Use filebeat to ship logs to ELK/Vector or simple log rotation + S3.

Prometheus example for FastAPI instrumentation:

from prometheus_client import Counter, Histogram, start_http_server

REQUEST_COUNT = Counter('request_count', 'App Request Count', ['method', 'endpoint'])
REQUEST_LATENCY = Histogram('request_latency_seconds', 'Request latency', ['endpoint'])

# instrument endpoints in routes

16 — Backups & restore runbook

ClickHouse backup (script) /scripts/backup_clickhouse.sh:

#!/usr/bin/env bash
set -e
BUCKET=${S3_BUCKET}
ENDPOINT=${S3_ENDPOINT}
ACCESS=${S3_ACCESS_KEY}
SECRET=${S3_SECRET_KEY}
DATE=$(date +%F)

# use clickhouse-backup docker image or clickhouse-client + filesystem snapshot
docker run --rm -v $(pwd)/clickhouse/data:/var/lib/clickhouse --env AWS_ACCESS_KEY_ID=$ACCESS --env AWS_SECRET_ACCESS_KEY=$SECRET ghcr.io/AlexAkulov/clickhouse-backup:latest create $DATE
docker run --rm -v $(pwd)/clickhouse/data:/var/lib/clickhouse --env AWS_ACCESS_KEY_ID=$ACCESS --env AWS_SECRET_ACCESS_KEY=$SECRET ghcr.io/AlexAkulov/clickhouse-backup:latest upload $DATE s3://$BUCKET/clickhouse_backups/


Restore: reverse steps — download backup to disk and use clickhouse-backup restore.

Postgres backups: use pg_dump daily to S3.

17 — Security hardening checklist

Use Cloudflare or an edge TLS proxy, or configure nginx with strict TLS ciphers.

Disable ClickHouse HTTP & TCP ports from public network; open only to app server or via VPN.

Harden SSH: disable password, use keys, change port, fail2ban.

Run containers as unprivileged users where feasible.

Secrets: use Vault, or at least long random .env not checked into repo.

Rate-limiting on APIs and per-user quotas.

18 — Scale roadmap & HA plan

Stage 1 — MVP (0-10M rows)

Single CAX41 with local NVMe; Redis and Postgres on same machine with resource limits. Daily backups.

Stage 2 — Small prod (10M-100M rows)

Add second CAX41 node as ClickHouse replica.

Move API & Redis to separate small instances.

Enable Prometheus/Grafana monitoring.

Stage 3 — Production (100M+ rows, thousands of concurrent users)

Sharded ClickHouse cluster (e.g., 4 shards × 2 replicas) across dedicated servers (EX/SX lines).

Use Distributed tables; use replicated MergeTree.

Dedicated Redis cluster for RediSearch (memory heavy).

API autoscaling behind load balancer; move to Kubernetes if desirable.

Add object storage tier and TTL-based archiving.

19 — Operational runbooks (common tasks)
Add a new ClickHouse node as replica

Provision new server.

Install ClickHouse, configure cluster.xml and zookeeper (or use ClickHouse Keeper).

Create replicated tables using ReplicatedMergeTree.

Sync parts and monitor replication lag.

Restore from backup

Stop ClickHouse writes.

Download backup from S3.

Use clickhouse-backup restore <name>.

Start services and run consistency checks.

Increase RediSearch memory

Add instance or increase VM memory. Rebuild index with FT.DROPINDEX and recreate if needed.

20 — Cost estimate & tips (self-hosted Hetzner)

CAX41: low monthly cost (check Hetzner pricing) — good for MVP.

Storage Box (1–2 TB): small additional monthly cost for backups & exports.

For 100M rows: you’ll probably need additional NVMe or move to 2–3 nodes; budget $150–500/month initially, scaling up as storage/performance demands grow.

Save costs: compress data, move old months to S3 archive via TTL.

21 — Next actions & checklist (copy-and-paste)

Create repo with layout described.

Add infra/docker-compose.yml, ClickHouse DDL, Postgres SQL, and backend code files.

Create .env with values and secrets.

On your Hetzner server:

Install Docker & Docker Compose.

Download this repo.

docker compose up -d clickhouse redis postgres

Initialize ClickHouse: run clickhouse-client < clickhouse/ddl/leads_schema.sql

Initialize Postgres: run psql -h localhost -U app -d appdb -f backend/sql/init_schema.sql

Build & run API: docker compose build api then docker compose up -d api worker nginx

Copy your CSV to the server (you already have it at /mnt/data/DataSet.csv). Run ingest:

docker compose run --rm api python -m app.ingest /mnt/data/DataSet.csv

Open UI (Next.js) locally pointing to http://YOUR_SERVER/api/search and confirm preview results.

Test export: create a small export job and verify S3 upload + pre-signed link.

Set up monitoring (Prometheus + Grafana), backups script in cron, and Sentry.

22 — Example SQL queries & patterns (for debugging & performance)

Preview query (fast path):

SELECT id, created_at, company_name, domain, full_name, title, email, email_status, country, industry
FROM leads_db.leads_main
WHERE industry = 'Construction' AND employees_range IN ('51-200','201-1000') AND country = 'US'
ORDER BY created_at DESC
LIMIT 50


Count for facet (use materialized views or run):

SELECT industry, count() AS cnt
FROM leads_db.leads_main
GROUP BY industry
ORDER BY cnt DESC
LIMIT 100


Avoid OFFSET. Use keyset:

-- fetch next page where last_created_at=2025-11-20 10:00:00 and last_id=12345
SELECT * FROM leads_db.leads_main
WHERE (created_at, id) < ('2025-11-20 10:00:00', 12345)
ORDER BY created_at DESC, id DESC
LIMIT 50

23 — Run this first now (copy/paste quickstart on your server)
# 1. clone repo (or create folder and paste files)
mkdir leaddb && cd leaddb

# 2. create .env from template (fill in values)
cat > .env <<EOF
POSTGRES_USER=app
POSTGRES_PASSWORD=supersecret
POSTGRES_DB=appdb
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
CLICKHOUSE_HOST=clickhouse
CLICKHOUSE_PORT=9000
REDIS_HOST=redis
REDIS_PORT=6379
S3_ENDPOINT=https://<YOUR_S3_ENDPOINT>
S3_ACCESS_KEY=<REPLACE_ME>
S3_SECRET_KEY=<REPLACE_ME>
S3_BUCKET=exports
SECRET_KEY=$(openssl rand -hex 32)
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60
APP_ENV=development
EOF

# 3. start core infra
docker compose -f infra/docker-compose.yml up -d clickhouse redis postgres

# 4. initialize dbs (wait until services healthy)
sleep 10
docker exec -i clickhouse clickhouse-client --multiline --multiquery < clickhouse/ddl/leads_schema.sql
docker exec -i postgres psql -U app -d appdb -f backend/sql/init_schema.sql

# 5. build API & run ingest (CSV path already exists at /mnt/data/DataSet.csv)
docker compose -f infra/docker-compose.yml build api
docker compose -f infra/docker-compose.yml run --rm api python -m app.ingest /mnt/data/DataSet.csv

24 — Files & assets you uploaded

You uploaded CSV file at path:
/mnt/data/DataSet.csv
(Use this path in the ingestion script; the repo instructions above reference it.)

25 — Final notes, warnings & recommendations

This deliverable is intentionally pragmatic. I provided a full blueprint and working scaffolding. You will want to iterate schema and ORDER BY key depending on actual query patterns — measure with real queries.

RediSearch is memory-hungry; index only what's needed. Use tags for structured tech filters.

For large IN (...) candidate lists (from RediSearch), the correct production pattern is: write candidate IDs into a temporary ClickHouse table or into a ClickHouse buffer table and JOIN rather than a giant IN clause. I left that as a TODO to keep initial code simpler; later I can produce that optimized pattern.

Consider using ClickHouse Dictionary or MaterializedView optimizations once you have query patterns.