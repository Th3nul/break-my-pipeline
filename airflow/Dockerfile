FROM apache/airflow:2.11.0-python3.12

USER airflow

COPY --chown=airflow:root requirements-dbt.txt /tmp/requirements-dbt.txt

RUN python -m venv /home/airflow/dbt-venv \
    && /home/airflow/dbt-venv/bin/pip install \
        --no-cache-dir \
        -r /tmp/requirements-dbt.txt \
    && /home/airflow/dbt-venv/bin/pip check \
    && /home/airflow/dbt-venv/bin/dbt --version

RUN python -c "import airflow, psycopg2, dotenv"
