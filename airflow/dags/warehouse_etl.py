from datetime import timedelta

import pendulum

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.trigger_rule import TriggerRule

from pipeline.load import run_pipeline
from pipeline.transform import run_transform
from pipeline.validate import run_validation
from pipeline.dbt_runner import run_dbt

from monitor.run import run_monitoring
from monitor.reconcile import reconcile_orders


default_args = {
    "owner": "data-engineering",
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
    "execution_timeout": timedelta(minutes=10),
}


with DAG(
    dag_id="warehouse_etl",
    description=(
        "Incremental ETL, dimensional warehouse, "
        "dbt transformations and data quality monitoring"
    ),
    default_args=default_args,
    start_date=pendulum.datetime(
        2026, 12, 12, tz="UTC"
    ),
    schedule="0 * * * *",
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    tags=[
        "etl",
        "warehouse",
        "dbt",
        "data-quality",
        "break-my-pipeline",
    ],
) as dag:

    extract_and_load = PythonOperator(
        task_id="extract_and_load",
        python_callable=run_pipeline,
        do_xcom_push=False,
    )

    transform_warehouse = PythonOperator(
        task_id="transform_warehouse",
        python_callable=run_transform,
        do_xcom_push=False,
    )

    build_dbt_models = PythonOperator(
        task_id="build_dbt_models",
        python_callable=run_dbt,
        do_xcom_push=False,
    )

    monitor_data_quality = PythonOperator(
        task_id="monitor_data_quality",
        python_callable=run_monitoring,
        trigger_rule=TriggerRule.ALL_DONE,
        do_xcom_push=False,
    )

    reconcile_source = PythonOperator(
        task_id="reconcile_source",
        python_callable=reconcile_orders,
        trigger_rule=TriggerRule.ALL_DONE,
        do_xcom_push=False,
    )

    validate_warehouse = PythonOperator(
        task_id="validate_warehouse",
        python_callable=run_validation,
        do_xcom_push=False,
    )

    (
        extract_and_load
        >> transform_warehouse
        >> build_dbt_models
        >> monitor_data_quality
        >> reconcile_source
        >> validate_warehouse
    )

    [
        extract_and_load,
        transform_warehouse,
        build_dbt_models,
        monitor_data_quality,
        reconcile_source,
    ] >> validate_warehouse
