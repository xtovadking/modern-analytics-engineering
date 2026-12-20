import os
import json
from hashlib import sha256
from pathlib import Path
from airflow.sdk import get_current_context
import subprocess
import pendulum
from datetime import timedelta
from airflow.sdk import dag, task

def run_directory():
    run_id = get_current_context()["run_id"]
    key = sha256(run_id.encode()).hexdigest()[:24]
    path = Path(os.environ["EMAP_ROOT"]) / "reports/airflow" / key
    return path


@dag(
    schedule=os.getenv("EMAP_BATCH_SCHEDULE") or None,
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1
)
def emap_batch_pipeline():

    @task(retries=0, execution_timeout=timedelta(minutes=30))
    def run_stage(stage):
        root = run_directory()
        if stage == "stage_products":
            root.mkdir(parents=True, exist_ok=False)
            (root / "run_started.json").write_text(json.dumps({
                "run_id": get_current_context()["run_id"]
            }))
        if (root / "quarantine.json").exists() or (root / "accepted.json").exists():
            raise RuntimeError("Use a new run, not a quarantined directory")
        subprocess.run(
            ["bash", "orchestration/run_emap.sh", stage],
            cwd=os.environ["EMAP_ROOT"],
            env={
                **os.environ,
                "EMAP_RUN_DIR": str(run_directory())
            },
            check=True
        )
    stages = [
        "stage_products",
        "ingest_batch",
        "transform_batch",
        "increment_products",
        "verify_batch",
        "verify_gold_sql"
    ]

    stages += [
        "reconcile_cdc",
        "publish_cdc_state",
        "dbt_build",
        "maintain_gold",
        "verify_analytics"
    ]
    stages.append("release_gate")

    tasks = [
        run_stage.override(task_id=stage)(stage)
        for stage in stages
    ]

    for upstream, downstream in zip(tasks, tasks[1:]):
        upstream >> downstream

    @task(trigger_rule="one_failed")
    def quarantine_run():
        root = run_directory()
        root.mkdir(parents=True, exist_ok=True)
        for artifact in ("accepted.json", "governance_release.json"):
            (root / artifact).unlink(missing_ok=True)
        path = root / "quarantine.json"
        path.write_text(json.dumps({
            "run_id": get_current_context()["run_id"],
            "status": "quarantined",
            "release_authorized": False
        }, indent=2))

        raise RuntimeError("EMAP execution quarantined")

    quarantine = quarantine_run()

    for stage_task in tasks:
        stage_task >> quarantine

emap_batch_pipeline()
