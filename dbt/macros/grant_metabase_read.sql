{% macro grant_metabase_read(relation) %}

    DO $metabase_grant$
    BEGIN
        IF EXISTS (
            SELECT 1
            FROM pg_catalog.pg_roles
            WHERE rolname = 'metabase_reader'
        ) THEN
            GRANT SELECT ON TABLE {{ relation }}
            TO metabase_reader;
        END IF;
    END;
    $metabase_grant$;

{% endmacro %}
