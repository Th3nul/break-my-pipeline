"""Validate exported Metabase dashboard definitions."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EXPECTED = {
    "Business Analytics Overview": 11,
    "Pipeline Observability": 11,
    "Data Quality Monitoring": 12,
    "Fault Injection & Recovery": 12,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def safe_path(relative_path):
    path = (ROOT / relative_path).resolve()

    require(
        path.is_relative_to(ROOT),
        f"Invalid export path: {relative_path}",
    )

    require(
        path.is_file(),
        f"Missing export file: {relative_path}",
    )

    return path


def validate_exports():
    manifest = read_json(ROOT / "manifest.json")

    require(
        manifest["format_version"] == 1,
        "Unsupported export format",
    )

    require(
        manifest["database"] == "warehouse",
        "Unexpected database",
    )

    require(
        manifest["dashboard_count"] == 4,
        "Unexpected dashboard count",
    )

    require(
        len(manifest["dashboards"]) == 4,
        "Invalid manifest inventory",
    )

    actual_counts = {}
    referenced_sql = set()
    referenced_definitions = set()
    question_ids = set()
    dashboard_card_ids = set()

    for entry in manifest["dashboards"]:
        definition_path = safe_path(entry["definition"])
        referenced_definitions.add(definition_path)

        definition = read_json(definition_path)
        name = definition["name"]
        cards = definition["cards"]

        require(
            name == entry["name"],
            "Dashboard name mismatch",
        )

        require(
            name not in actual_counts,
            f"Duplicate dashboard: {name}",
        )

        require(
            len(cards) == EXPECTED.get(name),
            f"Incorrect card count: {name}",
        )

        require(
            len(cards) == entry["card_count"],
            f"Manifest count mismatch: {name}",
        )

        actual_counts[name] = len(cards)

        for card in cards:
            question_id = card["source_question_id"]
            card_id = card["source_dashboard_card_id"]

            require(
                question_id not in question_ids,
                f"Duplicate question ID: {question_id}",
            )

            require(
                card_id not in dashboard_card_ids,
                f"Duplicate dashboard card ID: {card_id}",
            )

            question_ids.add(question_id)
            dashboard_card_ids.add(card_id)

            sql_path = safe_path(card["sql_file"])

            require(
                sql_path not in referenced_sql,
                f"Duplicate SQL reference: {sql_path}",
            )

            referenced_sql.add(sql_path)

            sql = sql_path.read_text(
                encoding="utf-8"
            ).strip()

            stages = card["dataset_query"]["stages"]

            require(
                len(stages) == 1,
                f"Unsupported query: {card['name']}",
            )

            require(
                stages[0]["lib/type"] == "mbql.stage/native",
                f"Non-native query: {card['name']}",
            )

            require(
                sql == stages[0]["native"].strip(),
                f"SQL mismatch: {card['name']}",
            )

            require(
                sql.upper().startswith(("SELECT", "WITH")),
                f"Unexpected SQL prefix: {card['name']}",
            )

            require(
                card["database"] == "warehouse",
                "Unexpected card database",
            )

            require(
                "database" not in card["dataset_query"],
                "Installation-specific database ID found",
            )

            position = card["position"]

            require(
                position["row"] >= 0
                and position["col"] >= 0
                and position["size_x"] > 0
                and position["size_y"] > 0,
                f"Invalid layout: {card['name']}",
            )

            require(
                bool(card["display"]),
                f"Missing visualization: {card['name']}",
            )

        print(f"PASS: {name} ({len(cards)} cards)")

    require(
        actual_counts == EXPECTED,
        "Dashboard inventory mismatch",
    )

    actual_sql = {
        path.resolve()
        for path in (ROOT / "queries").rglob("*.sql")
    }

    actual_definitions = {
        path.resolve()
        for path in (ROOT / "definitions").glob("*.json")
    }

    require(
        actual_sql == referenced_sql,
        "Unreferenced or missing SQL files",
    )

    require(
        actual_definitions == referenced_definitions,
        "Unreferenced or missing dashboard definitions",
    )

    require(
        len(referenced_sql) == manifest["sql_file_count"] == 46,
        "SQL file count mismatch",
    )

    require(
        len(dashboard_card_ids) == manifest["card_count"] == 46,
        "Dashboard card count mismatch",
    )

    print("PASS: SQL and JSON consistency")
    print("PASS: Dashboard inventory")
    print("PASS: Unique question and card IDs")
    print("PASS: Layout metadata")
    print("PASS: Database reference portability")
    print("ALL DASHBOARD EXPORT VALIDATIONS PASSED")


if __name__ == "__main__":
    validate_exports()
