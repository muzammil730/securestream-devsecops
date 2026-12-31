#!/bin/sh
set -eu

app_role="${DB_APP_USER:-}"

if [ -z "$app_role" ]; then
    app_role="$(psql -X -qAt -v ON_ERROR_STOP=1 \
        -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<'ROLE_SQL'
SELECT DISTINCT r.rolname
FROM pg_proc p
CROSS JOIN LATERAL aclexplode(p.proacl) a
JOIN pg_roles r ON r.oid = a.grantee
WHERE p.oid = 'public.lookup_login(text)'::regprocedure
  AND a.privilege_type = 'EXECUTE'
  AND r.rolcanlogin
  AND r.oid <> p.proowner;
ROLE_SQL
    )"
fi

case "$app_role" in
    ''|*[!a-zA-Z0-9_]*)
        echo "ERROR | Could not identify unique application role"
        exit 1
        ;;
esac

echo "Migration application role: $app_role"

psql -v ON_ERROR_STOP=1 \
    -U "$POSTGRES_USER" \
    -d "$POSTGRES_DB" \
    -v app_role="$app_role" <<'SQL'

BEGIN;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_roles
        WHERE rolname = 'securestream_admin_stats'
    ) THEN
        CREATE ROLE securestream_admin_stats
            NOLOGIN NOINHERIT NOBYPASSRLS;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO securestream_admin_stats;

GRANT SELECT (id, role)
ON public.users TO securestream_admin_stats;

GRANT SELECT (status)
ON public.jobs TO securestream_admin_stats;

DROP POLICY IF EXISTS admin_stats_user_check ON public.users;

CREATE POLICY admin_stats_user_check
ON public.users
FOR SELECT
TO securestream_admin_stats
USING (
    id = NULLIF(current_setting('app.user_id', true), '')::uuid
);

DROP POLICY IF EXISTS admin_stats_job_read ON public.jobs;

CREATE POLICY admin_stats_job_read
ON public.jobs
FOR SELECT
TO securestream_admin_stats
USING (true);

CREATE OR REPLACE FUNCTION public.admin_job_counts()
RETURNS TABLE(job_status text, total bigint)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public, pg_temp
AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM public.users u
        WHERE u.id = NULLIF(
            current_setting('app.user_id', true), ''
        )::uuid
        AND u.role = 'admin'
    ) THEN
        RAISE EXCEPTION 'Administrator access required'
            USING ERRCODE = '42501';
    END IF;

    RETURN QUERY
        SELECT j.status::text, COUNT(*)
        FROM public.jobs j
        GROUP BY j.status;
END;
$$;

GRANT CREATE ON SCHEMA public TO securestream_admin_stats;

ALTER FUNCTION public.admin_job_counts()
OWNER TO securestream_admin_stats;

REVOKE CREATE ON SCHEMA public FROM securestream_admin_stats;

REVOKE ALL ON FUNCTION public.admin_job_counts() FROM PUBLIC;

GRANT EXECUTE ON FUNCTION public.admin_job_counts()
TO :"app_role";

COMMIT;

SQL
