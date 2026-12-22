"""Export project Metabase dashboards and native SQL definitions."""

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EXPECTED_DASHBOARDS = {
    "Business Analytics Overview": 11,
    "Pipeline Observability": 11,
    "Data Quality Monitoring": 12,
    "Fault Injection & Recovery": 12,
}

EXPORT_SQL = """
SELECT COALESCE(
    json_agg(row_to_json(export_rows)), '[]'::json
)
FROM (
    SELECT
        d.id AS dashboard_id,
        d.name AS dashboard_name,
        d.description AS dashboard_description,
        d.parameters::json AS dashboard_parameters,
        d.width AS dashboard_width,
        d.auto_apply_filters,
        dc.id AS dashboard_card_id,
        dc.row,
        dc.col,
        dc.size_x,
        dc.size_y,
        dc.parameter_mappings::json AS parameter_mappings,
        dc.visualization_settings::json AS card_settings,
        dc.dashboard_tab_id,
        dc.action_id,
        (
            SELECT COUNT(*)
            FROM dashboardcard_series ds
            WHERE ds.dashboardcard_id = dc.id
        ) AS series_count,
        c.id AS question_id,
        c.name AS question_name,
        c.description AS question_description,
        c.display,
        c.archived,
        c.database_id,
        c.query_type,
        c.dataset_query::json AS dataset_query,
        c.visualization_settings::json AS question_settings,
        c.parameters::json AS question_parameters,
        c.parameter_mappings::json AS question_parameter_mappings
    FROM report_dashboard d
    JOIN report_dashboardcard dc
        ON dc.dashboard_id = d.id
    JOIN report_card c
        ON c.id = dc.card_id
    WHERE d.name IN (
        'Business Analytics Overview',
        'Pipeline Observability',
        'Data Quality Monitoring',
        'Fault Injection & Recovery'
    )
    AND NOT d.archived
    ORDER BY d.name, dc.row, dc.col, dc.id
) AS export_rows;
"""


def slug(value):
    return re.sub(
        r"[^a-z0-9]+", "-", value.lower()
    ).strip("-")


def fetch_metadata():
    result = subprocess.run(
        [
            "docker", "exec",
            "break-pipeline-db",
            "psql",
            "-X", "-q", "-A", "-t",
            "-v", "ON_ERROR_STOP=1",
            "-U", "dev",
            "-d", "metabase_meta",
            "-c", EXPORT_SQL,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def extract_sql(dataset_query):
    stages = dataset_query.get("stages", [])

    if len(stages) != 1:
        raise ValueError("Unsupported query stage count")

    stage = stages[0]

    if stage.get("lib/type") != "mbql.stage/native":
        raise ValueError("Expected a native SQL stage")

    sql = stage.get("native")

    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("Native SQL is missing")

    return sql.strip() + "\n"


def write_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(
            content,
            indent=2,
            ensure_ascii=False,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )


def export_dashboards():
    rows = fetch_metadata()
    dashboards = {}
    sql_files = {}

    for row in rows:
        name = row["dashboard_name"]
        dashboard_slug = slug(name)

        if row["archived"]:
            raise ValueError("Archived question attached")

        if row["query_type"] != "native":
            raise ValueError("Non-native question attached")

        if (
            row["dashboard_tab_id"] is not None
            or row["action_id"] is not None
            or row["series_count"] != 0
        ):
            raise ValueError(
                "Unsupported dashboard dependency"
            )

        if name not in dashboards:
            dashboards[name] = {
                "source_dashboard_id": row["dashboard_id"],
                "name": name,
                "description": row["dashboard_description"],
                "parameters": row["dashboard_parameters"],
                "width": row["dashboard_width"],
                "auto_apply_filters": row["auto_apply_filters"],
                "cards": [],
            }

        sql = extract_sql(row["dataset_query"])

        question_id = row["question_id"]
        question_name = row["question_name"]

        filename = (
            f"{question_id:03d}-"
            f"{slug(question_name)}.sql"
        )

        relative_path = (
            Path("queries")
            / dashboard_slug
            / filename
        )

        sql_files[relative_path] = sql

        query_definition = dict(row["dataset_query"])

        # Database IDs are installation-specific.
        query_definition.pop("database", None)

        dashboards[name]["cards"].append({
            "source_dashboard_card_id": row["dashboard_card_id"],
            "source_question_id": question_id,
            "name": question_name,
            "description": row["question_description"],
            "display": row["display"],
            "database": "warehouse",
            "sql_file": relative_path.as_posix(),
            "dataset_query": query_definition,
            "visualization_settings": row["question_settings"],
            "parameters": row["question_parameters"],
            "question_parameter_mappings":
                row["question_parameter_mappings"],
            "dashboard_visualization_settings":
                row["card_settings"],
            "parameter_mappings": row["parameter_mappings"],
            "position": {
                "row": row["row"],
                "col": row["col"],
                "size_x": row["size_x"],
                "size_y": row["size_y"],
            },
        })

    actual_counts = {
        name: len(definition["cards"])
        for name, definition in dashboards.items()
    }

    if actual_counts != EXPECTED_DASHBOARDS:
        raise ValueError(
            f"Unexpected dashboard counts: {actual_counts}"
        )

    expected_total = sum(EXPECTED_DASHBOARDS.values())

    if len(sql_files) != expected_total:
        raise ValueError("Unexpected SQL file count")

    database_ids = {row["database_id"] for row in rows}

    if len(database_ids) != 1:
        raise ValueError("Multiple source databases detected")

    manifest = {
        "format_version": 1,
        "database": "warehouse",
        "dashboard_count": len(dashboards),
        "card_count": expected_total,
        "sql_file_count": len(sql_files),
        "dashboards": [],
    }

    for relative_path, sql in sql_files.items():
        destination = ROOT / relative_path
        destination.parent.mkdir(
            parents=True, exist_ok=True
        )
        destination.write_text(sql, encoding="utf-8")

    for name, definition in dashboards.items():
        relative_path = (
            Path("definitions")
            / f"{slug(name)}.json"
        )

        write_json(ROOT / relative_path, definition)

        manifest["dashboards"].append({
            "name": name,
            "definition": relative_path.as_posix(),
            "card_count": len(definition["cards"]),
        })

        print(
            f"EXPORTED: {name} "
            f"({len(definition['cards'])} cards)"
        )

    write_json(ROOT / "manifest.json", manifest)

    print(f"Dashboards exported: {len(dashboards)}")
    print(f"Dashboard cards exported: {expected_total}")
    print(f"SQL files exported: {len(sql_files)}")
    print("DASHBOARD EXPORT COMPLETED")


if __name__ == "__main__":
    export_dashboards()
