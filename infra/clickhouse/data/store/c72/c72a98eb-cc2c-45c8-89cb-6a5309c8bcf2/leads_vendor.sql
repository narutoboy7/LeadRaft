ATTACH TABLE _ UUID '40593128-5148-4586-8275-a47723175195'
(
    `id` UInt64,
    `vendor_id` String,
    `vendor_index` String,
    `vendor_type` String,
    `raw_json` String,
    `created_at` DateTime DEFAULT now()
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(created_at)
ORDER BY id
SETTINGS index_granularity = 8192
