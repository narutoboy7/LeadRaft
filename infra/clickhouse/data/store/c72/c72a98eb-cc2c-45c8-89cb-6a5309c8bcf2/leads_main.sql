ATTACH TABLE _ UUID 'b20cb995-68a8-430d-8123-27dde64aabe9'
(
    `id` UInt64,
    `created_at` DateTime,
    `company_name` LowCardinality(String),
    `domain` LowCardinality(String),
    `first_name` LowCardinality(String),
    `last_name` LowCardinality(String),
    `full_name` String,
    `title` String,
    `seniority` LowCardinality(String),
    `department` LowCardinality(String),
    `email` String,
    `email_status` LowCardinality(String),
    `phone` String,
    `country` LowCardinality(String),
    `region` LowCardinality(String),
    `city` LowCardinality(String),
    `industry` LowCardinality(String),
    `employees_range` LowCardinality(String),
    `revenue_range` LowCardinality(String),
    `funding_stage` LowCardinality(String),
    `technologies` Array(LowCardinality(String)),
    `keywords` Array(LowCardinality(String)),
    `source` LowCardinality(String),
    `is_active` UInt8 DEFAULT 1,
    `last_enriched_at` DateTime DEFAULT toDateTime('1970-01-01')
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(created_at)
ORDER BY (industry, country, employees_range, created_at, id)
SETTINGS index_granularity = 8192
