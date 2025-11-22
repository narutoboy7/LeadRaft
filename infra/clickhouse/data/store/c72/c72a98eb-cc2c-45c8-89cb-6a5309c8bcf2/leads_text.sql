ATTACH TABLE _ UUID '892e83bc-fb5e-47df-926c-94771bdaf63b'
(
    `id` UInt64,
    `text_blob` String,
    `person_title_full` String,
    `company_description` String,
    `linkedin_url` String,
    `other_urls` Array(String),
    `created_at` DateTime DEFAULT now()
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(created_at)
ORDER BY id
SETTINGS index_granularity = 8192
