from datetime import datetime, timedelta

from airflow.sdk import dag
from airflow.providers.standard.operators.python import PythonOperator

from src.extract.extract import run_extract
from src.extract.validate import run_validate
from src.transform.run_transform import run_transform
from src.load.load import run_load
from src.quality.checks import run_quality


@dag(
    dag_id="ecommerce_pipeline",
    description="Extract, validate, transform, load and check the e-commerce data",
    schedule="@daily",
    start_date=datetime(2026, 12, 8),
    catchup=False,
    default_args={"owner": "ramy", "retries": 2, "retry_delay": timedelta(minutes=1)},
)
def ecommerce_pipeline():
    extract_task = PythonOperator(task_id="extract", python_callable=run_extract)
    validate_task = PythonOperator(task_id="validate", python_callable=run_validate)
    transform_task = PythonOperator(task_id="transform", python_callable=run_transform)
    load_task = PythonOperator(task_id="load", python_callable=run_load)
    quality_task = PythonOperator(task_id="quality_check", python_callable=run_quality)

    extract_task >> validate_task >> transform_task >> load_task >> quality_task


ecommerce_pipeline()
