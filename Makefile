include versions.env
include .env

export POSTGRES_IMAGE POSTGRES_PASSWORD EMAP_DSN

PYTHON := .venv/bin/python

.PHONY: baseline-assessment

baseline-assessment:
	test "$(RESET_FIXTURE)" = "1"
	mkdir -p reports
	docker compose up -d --wait --wait-timeout 60 postgres
	$(PYTHON) ingestion/load_baseline.py --reset-fixture
	$(PYTHON) -m pytest tests/test_sales_contract.py \
		tests/test_baseline_integration.py -q \
		--junitxml=reports/baseline_acceptance.xml
	docker compose exec -T postgres \
		psql -U emap -d emap -v ON_ERROR_STOP=1 \
		< benchmarks/warehouse_baseline.sql \
		> reports/warehouse_baseline.txt
