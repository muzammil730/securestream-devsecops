#!/usr/bin/env bash
set -euo pipefail

psql -X -v ON_ERROR_STOP=1 \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_DB" <<'SQL'

\getenv app_password DB_APP_PASSWORD
\getenv worker_password DB_WORKER_PASSWORD

BEGIN;

CREATE ROLE securestream_app LOGIN
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS
    PASSWORD :'app_password';

CREATE ROLE securestream_worker LOGIN
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS
    PASSWORD :'worker_password';

CREATE ROLE securestream_auth NOLOGIN
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;

GRANT USAGE ON SCHEMA public TO
    securestream_app,
    securestream_worker,
    securestream_auth;

-- Application privileges
GRANT SELECT (
    id, email, role, credit_balance,
    reserved_credits, created_at
) ON users TO securestream_app;

GRANT UPDATE (
    credit_balance, reserved_credits
) ON users TO securestream_app;

GRANT SELECT, INSERT ON jobs TO securestream_app;

GRANT SELECT, INSERT ON credit_transactions
    TO securestream_app;

GRANT INSERT ON audit_logs TO securestream_app;

-- Worker privileges
GRANT SELECT (
    id, credit_balance, reserved_credits
) ON users TO securestream_worker;

GRANT UPDATE (
    credit_balance, reserved_credits
) ON users TO securestream_worker;

GRANT SELECT ON jobs TO securestream_worker;

GRANT UPDATE (
    status, attempts, lease_token, heartbeat_at,
    error_message, output_path,
    updated_at, completed_at
) ON jobs TO securestream_worker;

GRANT SELECT, INSERT ON credit_transactions
    TO securestream_worker;

GRANT INSERT ON audit_logs TO securestream_worker;

GRANT USAGE ON ALL SEQUENCES IN SCHEMA public
    TO securestream_app, securestream_worker;

-- Restricted authentication privileges
GRANT SELECT (id, email, password_hash, role)
    ON users TO securestream_auth;

GRANT INSERT (email, password_hash, credit_balance)
    ON users TO securestream_auth;

-- Enable and enforce Row-Level Security
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE users FORCE ROW LEVEL SECURITY;

ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs FORCE ROW LEVEL SECURITY;

ALTER TABLE credit_transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE credit_transactions FORCE ROW LEVEL SECURITY;

ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs FORCE ROW LEVEL SECURITY;

-- User isolation policies
CREATE POLICY own_user ON users
    TO securestream_app
    USING (
        id = NULLIF(
            current_setting('app.user_id', true), ''
        )::uuid
    )
    WITH CHECK (
        id = NULLIF(
            current_setting('app.user_id', true), ''
        )::uuid
    );

CREATE POLICY own_jobs ON jobs
    TO securestream_app
    USING (
        user_id = NULLIF(
            current_setting('app.user_id', true), ''
        )::uuid
    )
    WITH CHECK (
        user_id = NULLIF(
            current_setting('app.user_id', true), ''
        )::uuid
    );

CREATE POLICY own_credits ON credit_transactions
    TO securestream_app
    USING (
        user_id = NULLIF(
            current_setting('app.user_id', true), ''
        )::uuid
    )
    WITH CHECK (
        user_id = NULLIF(
            current_setting('app.user_id', true), ''
        )::uuid
    );

CREATE POLICY app_audit_insert ON audit_logs
    FOR INSERT TO securestream_app
    WITH CHECK (
        user_id IS NULL OR
        user_id = NULLIF(
            current_setting('app.user_id', true), ''
        )::uuid
    );

-- Worker policies
CREATE POLICY worker_users ON users
    TO securestream_worker
    USING (true) WITH CHECK (true);

CREATE POLICY worker_jobs ON jobs
    TO securestream_worker
    USING (true) WITH CHECK (true);

CREATE POLICY worker_credits ON credit_transactions
    TO securestream_worker
    USING (true) WITH CHECK (true);

CREATE POLICY worker_audit ON audit_logs
    FOR INSERT TO securestream_worker
    WITH CHECK (true);

-- Authentication policies
CREATE POLICY auth_lookup ON users
    FOR SELECT TO securestream_auth
    USING (true);

CREATE POLICY auth_register ON users
    FOR INSERT TO securestream_auth
    WITH CHECK (
        role = 'user' AND reserved_credits = 0
    );

-- Restricted authentication functions
CREATE FUNCTION public.lookup_login(p_email TEXT)
RETURNS TABLE (
    id UUID,
    password_hash TEXT,
    role VARCHAR
)
LANGUAGE sql
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $$
    SELECT u.id, u.password_hash, u.role
    FROM public.users AS u
    WHERE u.email = p_email;
$$;

CREATE FUNCTION public.register_user(
    p_email TEXT,
    p_password_hash TEXT,
    p_credits INTEGER
)
RETURNS UUID
LANGUAGE sql
SECURITY DEFINER
SET search_path = pg_catalog, pg_temp
AS $$
    INSERT INTO public.users (
        email, password_hash, credit_balance
    )
    VALUES (p_email, p_password_hash, p_credits)
    RETURNING id;
$$;

GRANT CREATE ON SCHEMA public TO securestream_auth;

ALTER FUNCTION public.lookup_login(TEXT)
    OWNER TO securestream_auth;

ALTER FUNCTION public.register_user(TEXT, TEXT, INTEGER)
    OWNER TO securestream_auth;

REVOKE CREATE ON SCHEMA public FROM securestream_auth;

REVOKE ALL ON FUNCTION public.lookup_login(TEXT)
    FROM PUBLIC;

REVOKE ALL ON FUNCTION public.register_user(TEXT, TEXT, INTEGER)
    FROM PUBLIC;

GRANT EXECUTE ON FUNCTION public.lookup_login(TEXT)
    TO securestream_app;

GRANT EXECUTE ON FUNCTION public.register_user(TEXT, TEXT, INTEGER)
    TO securestream_app;

COMMIT;
SQL
