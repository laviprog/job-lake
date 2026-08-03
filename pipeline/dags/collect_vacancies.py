from datetime import UTC, datetime, timedelta

from airflow.providers.docker.operators.docker import DockerOperator
from airflow.sdk import DAG

STORAGE_ENV = {
    "ICEBERG_REST_URI": "{{ conn.joblake_storage.extra_dejson.iceberg_rest_uri }}",
    "JOBLAKE_WAREHOUSE": "{{ conn.joblake_storage.extra_dejson.warehouse }}",
    "S3_ENDPOINT": "{{ conn.joblake_storage.extra_dejson.s3_endpoint }}",
    "AWS_REGION": "{{ conn.joblake_storage.extra_dejson.region }}",
    "RUSTFS_ACCESS_KEY": "{{ conn.joblake_storage.login }}",
    "RUSTFS_SECRET_KEY": "{{ conn.joblake_storage.password }}",
}


def build_collector_dag(source: str) -> DAG:
    environment = dict(STORAGE_ENV)
    if source == "hh":
        environment["HH_API_KEY"] = "{{ conn.hh_api.password }}"

    with DAG(
        dag_id=f"collect_{source}",
        description=f"Collect raw vacancy responses from {source} into Bronze",
        schedule="@daily",
        start_date=datetime(2026, 7, 1, tzinfo=UTC),
        catchup=source == "hh",
        max_active_runs=1,
        tags=["bronze", "collector", source],
    ) as dag:
        DockerOperator(
            task_id="collect",
            image="joblake/collector:0.0.1",
            docker_url="tcp://docker-socket-proxy:2375",
            network_mode="job-lake-network",
            environment=environment,
            auto_remove="success",
            mount_tmp_dir=False,
            retries=2,
            retry_delay=timedelta(minutes=2),
            execution_timeout=timedelta(hours=2),
            command=[
                "run",
                "--source",
                source,
                "--run-id",
                "{{ dag_run.run_id }}",
                "--data-interval-start",
                "{{ data_interval_start.isoformat() }}",
                "--data-interval-end",
                "{{ data_interval_end.isoformat() }}",
            ],
        )

    return dag


collect_habr_career = build_collector_dag("habr_career")
collect_hh = build_collector_dag("hh")
