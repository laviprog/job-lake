import os
from datetime import timedelta

from airflow.providers.docker.operators.docker import DockerOperator
from airflow.sdk import DAG

JOB_ENV = {
    "ICEBERG_REST_URI": os.getenv("ICEBERG_REST_URI", "http://lakekeeper:8181/catalog"),
    "JOBLAKE_WAREHOUSE": os.getenv("JOBLAKE_WAREHOUSE", "joblake"),
    "S3_ENDPOINT": os.getenv("S3_ENDPOINT", "http://rustfs:9000"),
    "AWS_ACCESS_KEY_ID": os.getenv("AWS_ACCESS_KEY_ID", "admin"),
    "AWS_SECRET_ACCESS_KEY": os.getenv("AWS_SECRET_ACCESS_KEY", "adminadmin"),
    "AWS_REGION": os.getenv("AWS_REGION", "us-east-1"),
}

with DAG(
    dag_id="spark_smoke_test",
    description="Submits a trivial PySpark job to verify the Spark cluster wiring",
    schedule=None,
    catchup=False,
    tags=["smoke-test"],
):
    DockerOperator(
        task_id="smoke_test",
        image="joblake/spark:4.1.2",
        docker_url="tcp://docker-socket-proxy:2375",
        network_mode="job-lake-network",
        environment=JOB_ENV,
        auto_remove="success",
        execution_timeout=timedelta(minutes=15),
        mount_tmp_dir=False,
        command=(
            'bash -c "spark-submit --master spark://spark-master:7077 '
            "--conf spark.driver.host=$(hostname -i) "
            '/opt/spark-apps/smoke_test.py"'
        ),
    )
