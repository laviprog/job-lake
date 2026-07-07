from airflow.providers.apache.spark.operators.spark_submit import SparkSubmitOperator
from airflow.sdk import DAG

with DAG(
    dag_id="spark_smoke_test",
    description="Submits a trivial PySpark job to verify the Spark cluster wiring",
    schedule=None,
    catchup=False,
    tags=["smoke-test"],
):
    SparkSubmitOperator(
        task_id="submit_smoke_job",
        conn_id="spark_default",
        application="/opt/spark-apps/smoke_test.py",
        name="smoke-test",
        verbose=True,
    )
