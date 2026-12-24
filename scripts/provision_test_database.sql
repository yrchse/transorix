-- Provision an isolated PostgreSQL environment for automated testing.
-- Execute once on a fresh environment using the psql client.

\set ON_ERROR_STOP on

-- Validate provisioning prerequisites before creating database resources.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_database
        WHERE datname = 'transorix_db'
    ) THEN
        RAISE EXCEPTION
            'Development database must be provisioned first';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'transorix_app'
    ) THEN
        RAISE EXCEPTION
            'Development application role must exist before migration';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM pg_database AS db
        CROSS JOIN LATERAL aclexplode(
            COALESCE(db.datacl, acldefault('d', db.datdba))
        ) AS privilege
        WHERE db.datname = 'transorix_db'
          AND privilege.grantee = 0
          AND privilege.privilege_type = 'CONNECT'
    ) THEN
        RAISE EXCEPTION
            'Restrict PUBLIC connectivity to the development database first';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname IN (
            'transorix_test_app',
            'transorix_test_migrator'
        )
    ) OR EXISTS (
        SELECT 1
        FROM pg_database
        WHERE datname = 'transorix_test_db'
    ) THEN
        RAISE EXCEPTION
            'Test database or roles already exist; provisioning stopped';
    END IF;
END;
$$;


-- Create restricted database roles for application and migration operations.
CREATE ROLE transorix_test_app
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION;

CREATE ROLE transorix_test_migrator
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION;


-- Assign passwords interactively without storing credentials in source control.
\password transorix_test_app
\password transorix_test_migrator


-- Verify that test roles cannot access the development database.
DO $$
BEGIN
    IF has_database_privilege(
        'transorix_test_app',
        'transorix_db',
        'CONNECT'
    ) OR has_database_privilege(
        'transorix_test_migrator',
        'transorix_db',
        'CONNECT'
    ) THEN
        RAISE EXCEPTION
            'Test roles must not have development database access';
    END IF;
END;
$$;


-- Create the isolated database under the test migration role.
CREATE DATABASE transorix_test_db
    OWNER transorix_test_migrator;


-- Restrict database connectivity to the designated test roles.
REVOKE CONNECT ON DATABASE transorix_test_db
FROM PUBLIC;

GRANT CONNECT ON DATABASE transorix_test_db
TO transorix_test_app, transorix_test_migrator;


-- Establish schema permissions within the isolated database.
\connect transorix_test_db

REVOKE CREATE ON SCHEMA public
FROM PUBLIC;

GRANT USAGE ON SCHEMA public
TO transorix_test_app;

GRANT USAGE, CREATE ON SCHEMA public
TO transorix_test_migrator;