from pathlib import Path

from airflow.models import DagBag
from airflow.providers.docker.operators.docker import DockerOperator

DAGS_DIR = Path(__file__).parents[1] / "dags"


def test_collector_dags_load_without_import_errors():
    dag_bag = DagBag(dag_folder=str(DAGS_DIR), include_examples=False, safe_mode=False)

    assert dag_bag.import_errors == {}
    assert {"collect_habr_career", "collect_hh"} <= set(dag_bag.dags)


def test_collectors_run_in_one_shot_containers():
    dag_bag = DagBag(dag_folder=str(DAGS_DIR), include_examples=False, safe_mode=False)

    for dag_id in ("collect_habr_career", "collect_hh"):
        task = dag_bag.dags[dag_id].get_task("collect")
        assert isinstance(task, DockerOperator)
        assert task.image == "joblake/collector:0.0.1"
        assert task.auto_remove == "success"
        assert isinstance(task.command, list)
        assert "{{ dag_run.run_id }}" in task.command
        assert task.environment["RUSTFS_ACCESS_KEY"] == "{{ conn.joblake_storage.login }}"


def test_hh_secret_is_only_injected_into_hh_task():
    dag_bag = DagBag(dag_folder=str(DAGS_DIR), include_examples=False, safe_mode=False)

    hh_task = dag_bag.dags["collect_hh"].get_task("collect")
    habr_task = dag_bag.dags["collect_habr_career"].get_task("collect")
    assert isinstance(hh_task, DockerOperator)
    assert isinstance(habr_task, DockerOperator)
    assert hh_task.environment["HH_API_KEY"] == "{{ conn.hh_api.password }}"
    assert "HH_API_KEY" not in habr_task.environment


def test_only_interval_aware_source_supports_catchup():
    dag_bag = DagBag(dag_folder=str(DAGS_DIR), include_examples=False, safe_mode=False)

    assert dag_bag.dags["collect_hh"].catchup is True
    assert dag_bag.dags["collect_habr_career"].catchup is False
