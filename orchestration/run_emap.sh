#!/usr/bin/env bash
set -e -o pipefail

cd "$EMAP_ROOT"

set -a
source versions.env
source .env
set +a

dc() {
  docker compose -f compose.yaml \
    -f compose.lakehouse.yaml \
    -f compose.analytics.yaml \
    -f compose.kafka.yaml \
    -f compose.flink.yaml "$@"
}

packages="org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:${ICEBERG_VERSION}"
packages+=",org.apache.iceberg:iceberg-aws-bundle:${ICEBERG_VERSION}"
packages+=",org.postgresql:postgresql:${POSTGRES_JDBC_VERSION}"

dbt_run() {
    "$EMAP_ROOT/.venv-dbt/bin/dbt" "$@" \
        --project-dir transformations/dbt \
        --profiles-dir transformations/dbt
}

case "$1" in
  stage_products)
    mkdir -p datasets/staged
    curl -fsS --max-time 10 --retry 2 \
      http://127.0.0.1:8765/products.json \
      -o datasets/staged/products.json.tmp
    mv datasets/staged/products.json.tmp datasets/staged/products.json
    ;;
  ingest_batch|transform_batch|increment_products|verify_batch)
    dc run --rm spark --master 'local[2]' \
      --conf spark.jars.ivy=/tmp/ivy \
      --packages "$packages" \
      "/workspace/processing/lakehouse/$1.py"
    ;;

  verify_gold_sql)
    result=$(dc exec -T trino trino \
      --user emap_orchestration \
      --output-format CSV_UNQUOTED \
      --execute "SELECT COUNT(*) = 1
        AND COUNT_IF(completed_revenue = DECIMAL '45.00') = 1
        FROM emap.gold.daily_sales")
    test "$result" = "true"
    ;;
  reconcile_cdc)
      "$EMAP_ROOT/.venv/bin/python" \
          streaming/reconcile_cdc.py \
          > "$EMAP_RUN_DIR/cdc.json"
      ;;
  publish_cdc_state)
      dc run --rm spark --master 'local[2]' \
          --conf spark.jars.ivy=/tmp/ivy \
          --packages "$packages" \
          /workspace/processing/lakehouse/publish_cdc_state.py \
          > "$EMAP_RUN_DIR/cdc_publish.txt"
      ;;
  dbt_build)
      dbt_run build --target-path "$EMAP_RUN_DIR/dbt-build"
      ;;
  maintain_gold)
      dc exec -T trino trino --user emap_orchestration \
          --execute "ALTER TABLE emap.gold.fct_sales EXECUTE optimize"
      ;;
  verify_analytics)
      dbt_run test --target-path "$EMAP_RUN_DIR/dbt-test"

      dc exec -T trino trino --user emap_orchestration \
          --output-format CSV_HEADER \
          --execute "$(cat transformations/dbt/analytics_acceptance.sql)" \
          > "$EMAP_RUN_DIR/gold.csv"
      ;;
  release_gate)
      "$EMAP_ROOT/.venv-airflow/bin/python" \
          orchestration/quality_gate.py
      ;;
  *) exit 64 ;;
esac
