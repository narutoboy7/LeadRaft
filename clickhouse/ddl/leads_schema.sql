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
  other_urls Array(String),
  created_at DateTime DEFAULT now()
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(created_at)
ORDER BY id
SETTINGS index_granularity = 8192;

-- leads_vendor (original metadata)
CREATE TABLE IF NOT EXISTS leads_db.leads_vendor (
  id UInt64,
  vendor_id String,
  vendor_index String,
  vendor_type String,
  raw_json String,
  created_at DateTime DEFAULT now()
) ENGINE = MergeTree()
PARTITION BY toYYYYMM(created_at)
ORDER BY id;
