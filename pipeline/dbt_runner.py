import logging
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parents[1]

DBT_PROJECT_DIR = ROOT_DIR / "dbt"

CONTAINER_DBT = Path(
    "/home/airflow/dbt-venv/bin/dbt"
)


def run_dbt():
    executable = (
        str(CONTAINER_DBT)
        if CONTAINER_DBT.is_file()
        else shutil.which("dbt")
    )

    if executable is None:
        raise RuntimeError("dbt executable not found")

    with tempfile.TemporaryDirectory(
        prefix="pipeline-dbt-"
    ) as workdir:

        command = [
            executable,
            "build",
            "--project-dir", str(DBT_PROJECT_DIR),
            "--profiles-dir", str(DBT_PROJECT_DIR),
            "--target-path", str(Path(workdir) / "target"),
            "--log-path", str(Path(workdir) / "logs"),
        ]

        logger.info("Starting dbt build")

        subprocess.run(
            command,
            check=True,
            env=os.environ.copy(),
            timeout=480,
        )

        logger.info("dbt build completed successfully")


if __name__ == "__main__":
    run_dbt()
