dc_all() (
    set -a
    source versions.env
    source .env
    set +a
    docker compose \
        -f compose.yaml \
        -f compose.lakehouse.yaml \
        -f compose.analytics.yaml \
        -f compose.kafka.yaml \
        -f compose.flink.yaml \
        -f compose.security.yaml \
        -f compose.monitoring.yaml "$@"
)
