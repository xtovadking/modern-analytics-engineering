#!/usr/bin/env bash
set -euo pipefail
for cmd in python3.11 docker make curl jq openssl htpasswd; do
    command -v "$cmd" >/dev/null || { echo "Missing: $cmd" >&2; exit 1; }
done
docker compose version
python3.11 -m compileall -q ingestion processing streaming orchestration governance analytics monitoring operations tests
python3.11 tests/test_release_regressions.py
python3.11 tests/test_consumer_recovery.py
echo "Local preflight passed; live stack validation still required."
