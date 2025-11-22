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
