set -a
source versions.env
source .env
set +a

export EMAP_ROOT="$PWD"
export AIRFLOW_HOME="$PWD/state/airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/orchestration/dags"
export AIRFLOW__CORE__EXECUTOR=LocalExecutor
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__API__HOST=127.0.0.1

db_url="postgresql+psycopg2://emap_airflow:${EMAP_AIRFLOW_PASSWORD}"
export AIRFLOW__DATABASE__SQL_ALCHEMY_CONN="$db_url@127.0.0.1:5433/emap_airflow"
