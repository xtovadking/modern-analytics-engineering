# Modern Analytics Engineering — EMAP Companion Repository

Official companion resources for *Modern Analytics Engineering* by **Xto Vadking**.

The Enterprise Modern Analytics Platform (EMAP) is a progressive, hands-on engineering project spanning warehouse modernization, open lakehouse storage, batch processing, distributed SQL, event ingestion, stream processing, orchestration, governance, business intelligence, and AI-ready analytics.

> **Implementation status:** This is an educational reference implementation for an isolated laboratory environment. All ten planned validation areas passed in GitHub Actions within their documented test scope on 20 December 2026, including live service integration, controlled recovery, governance probes, BI and AI-ready delivery, and an independent Kubernetes smoke test. See [Live laboratory validation](LIVE_VALIDATION.md) for observed results, evidence provenance, and remaining limitations. These separate workflows do not constitute a single final capstone acceptance run or a production-certified deployment.

## About the Book

*Modern Analytics Engineering* by **Xto Vadking**
is available on Amazon in three editions:

- [Kindle eBook](https://www.amazon.com/dp/B0HX2PKW4M)
- [Paperback](https://www.amazon.com/dp/B0HX2YSJG3)
- [Hardcover](https://www.amazon.com/dp/B0HX34R6RQ)

## Getting started

Download the repository using **Code → Download ZIP** on GitHub and extract it into an empty directory, or clone it:

```bash
git clone https://github.com/xtovadking/modern-analytics-engineering.git
cd modern-analytics-engineering
```

Follow P.3 and the chapter-specific installation instructions in the book. The lab uses a Linux-compatible shell, Python 3.11, Docker with Compose, and Java 17 in the designated containers. On Windows, use a suitable Linux environment such as WSL for the Bash-based labs. Review [versions.env](versions.env) and the [requirements](requirements/) directory for the intended version references. Confirm that the specified images, packages, and connector artifacts can be resolved before use.

Create local credentials and configuration files as specified in the relevant chapters. Never commit your `.env`, secret keys, certificates, generated reports, backups, or local runtime state. The repository does not include real secret keys, generated dependency locks, binaries/JARs, containers, or live acceptance reports. Generate dependency locks from actual installations using the procedures in P.3, 2.2, 4.3, 5.2, 7.2, and 9.1.

## Repository guide

| Directory or file | Purpose |
| --- | --- |
| `analytics/` | BI configuration, analytical features, AI retrieval, and delivery validation |
| `benchmarks/` | Baseline warehouse and analytics benchmarking resources |
| `contracts/`, `governance/` | Platform requirements, data product contracts, access and lineage controls |
| `datasets/fixtures/` | Synthetic order and product datasets |
| `infra/` | Infrastructure configuration for the chapter labs |
| `ingestion/`, `processing/lakehouse/` | Warehouse loading, batch migration, and lakehouse processing |
| `streaming/` | CDC reconciliation and streaming examples |
| `transformations/dbt/` | Governed analytical models and data tests |
| `orchestration/`, `monitoring/` | Workflow scheduling and operational monitoring |
| `operations/`, `tests/` | Preflight, verification, recovery, and acceptance checks |
| `manuscript_blocks/` | Numbered excerpts of commands and code examples from the manuscript |
| `compose*.yaml`, `versions.env` | Chapter-specific service configurations and version references |
| `.github/workflows/` | Automated local and live laboratory validation workflows |
| [`LIVE_VALIDATION.md`](LIVE_VALIDATION.md) | Consolidated observed validation results, evidence hashes, scope and limitations |

Use the consolidated named project files together with the book. The numbered excerpts include partial examples, SQL statements, commands, and configurations; they are not a sequence of standalone scripts to execute indiscriminately.

## Local verification

From the project root, using Python 3.11:

```bash
python3.11 tests/test_release_regressions.py
python3.11 tests/test_consumer_recovery.py
python3.11 -c "import runpy; runpy.run_path('tests/test_sales_contract.py')['test_sales_contract']()"
python3.11 -m compileall -q ingestion processing streaming orchestration governance analytics monitoring operations tests
```

After installing the chapter prerequisites, run:

```bash
bash operations/preflight.sh
```

The preflight and local suites do not establish live Kafka delivery, Flink checkpoint recovery, or service-level acceptance. The baseline database integration test requires the actual PostgreSQL environment and its dependencies.

## Progressive implementation

Complete the labs in chapter order. Do not start all services at once with every Compose variant.

### Chapter 1 — Baseline warehouse

Complete P.3–1.5, create the local `.env` as directed in 1.3, and install `requirements/dev.txt` in the specified virtual environment. Against the disposable local database only:

```bash
make baseline-assessment RESET_FIXTURE=1
```

The reference dataset contains three order lines and two completed order lines, with expected completed-order revenue of 45.00. Never reset the fixture after logical replication has been configured.

### Chapter 2 — Open lakehouse storage

In 2.2–2.5, start with `compose.lakehouse.initial.yaml` alongside `compose.yaml` (or follow the intermediate configuration in the book). Bootstrap Polaris, create the object-storage bucket, then provision the writer and storage policy.

Switch to `compose.lakehouse.yaml` only after dedicated writer storage credentials exist; the final configuration expects `LAKEHOUSE_ACCESS_KEY` and `LAKEHOUSE_SECRET_KEY`. Verify Java 17 in the Spark image and execute the chapter's lakehouse checks before proceeding.

### Chapter 3 — Distributed batch processing

In 3.1–3.5, create the `emap_ingest` user, grant the documented SELECT permissions, and set `EMAP_INGEST_PASSWORD`. Start the product fixture server in a separate terminal:

```bash
python3.11 -m http.server 8765 --bind 127.0.0.1 --directory datasets/fixtures
```

Use the Spark helper with the specified PostgreSQL JDBC artifact. Reconcile against the 45.00 fixture.

### Chapter 4 — Distributed SQL and dbt

In 4.1–4.5, install `requirements/dbt.txt` into its dedicated virtual environment and configure the profile as described in the book. Then run:

```bash
dbt debug --project-dir transformations/dbt --profiles-dir transformations/dbt
dbt build --project-dir transformations/dbt --profiles-dir transformations/dbt
```

The project reflects the final dbt-managed dimension. The optional `sales_line_incremental` model is disabled unless the lab is enabled with `--vars '{incremental_lab: true}'`. The deliberate failed-release dbt example is outside the active tests directory; copy it only for that exercise and remove it afterwards.

### Chapter 5 — Kafka and change data capture

In 5.2–5.5, initialize the Kafka cluster ID, PostgreSQL replication user and publication, Debezium connector, and outbox using the manuscript commands. The repository contains `compose.kafka.yaml` and connector configurations, including the outbox configuration generated by the documented jq command.

Grant the required SELECT permission on `source.products`. Suspend source writes for the controlled cancellation, restoration, and reconciliation exercise. Use `streaming/reconcile_cdc.py` and publish the reconciled export with `processing/lakehouse/publish_cdc_state.py`. This is a bounded, reconciled CDC materialization, not a continuous CDC sink.

### Chapter 6 — Flink and event-time processing

In 6.2–6.5, obtain the specified Kafka SQL, Iceberg, and Hadoop JARs using the manuscript commands. Start with `compose.flink.initial.yaml` and switch to `compose.flink.yaml` after Iceberg integration. Ensure both Flink containers can access the writable shared state mount.

Use fresh validation and late-event topics and a fresh validation destination. Complete the initial, late-event, resume, and savepoint exercises, then export `stream_windows.csv` and exactly one late-event object in `stream_late.json`. With `REPORT` set to the actual report directory, run:

```bash
python operations/verify_stream.py "$REPORT"
```

Record actual checkpoint and savepoint evidence separately.

### Chapter 7 — Orchestration and quality gates

In 7.2–7.5, create the Airflow metadata database and install Airflow with the versioned constraints. Source `orchestration/airflow_env.sh`, start the product fixture HTTP server, and use the consolidated dispatcher and DAG. The final DAG depends on the Debezium and dbt configurations. Use a fresh run ID for each complete experiment and never run parallel manual writers. A fixed synthetic fixture does not prove live freshness.

The dispatcher requires a successful Iceberg read-back receipt (`cdc_publish.txt`) for the reconciled bounded CDC export before release.

### Chapter 8 — Security and governance

In 8.2–8.5, after successful writer and storage setup, run the reader provisioner once:

```bash
bash governance/provision_reader.sh
```

The reader provisioner and scoped storage-access checks passed in the disposable governance validation workflow. If a grant fails, investigate the role and privilege; do not substitute writer credentials. Copy the base Trino configuration and apply `infra/trino/secure_templates/` (append the new `config.properties` settings rather than overwriting the base file). Create certificates and password files according to the chapter.

Inspect the actual Trino container user:

```bash
docker run --rm --entrypoint id trinodb/trino:484
```

Confirm that the container identity can traverse the configuration directory and read the secret files with appropriate ownership and permissions (0600 owner or 0640 correct group). Never make secrets world-readable. Keep internal writer endpoints inside the trusted local boundary. Inspect audit events from actual access probes. The [governance validation workflow](.github/workflows/governance-security-validation.yml) demonstrates correlation by actual Trino query ID and parsing the nested Kafka audit event payload. Suspend the consumer interface for candidate builds: automatically enforced online publication remains unresolved.

### Chapter 9 — BI and AI data delivery

In 9.1–9.5, install Superset 6.1.0 in its own Python 3.11 virtual environment using the release constraints demonstrated in the [BI and AI delivery workflow](.github/workflows/bi-ai-delivery-validation.yml). The verified dependency set includes Flask-Caching 2.3.1, rich 13.9.4 and cachetools 6.2.1. Run `pip check` before initializing the metadata store.

Create the BI and AI reader identities and remap Superset charts to a virtual SQL dataset over the governed relation:

```sql
SELECT order_date, completed_order_count, completed_revenue
FROM emap.gold.sales_metrics_v1;
```

Validate the chart-data API using the governed BI reader and capture the actual delivery artifacts. The feature history in this lab is synthetic, not a live CDC revision history. Include the feature snapshot export required by the verifier. The CI exercise establishes chart API behavior and AI-ready retrieval rather than browser-level dashboard authorization or live model inference.

### Chapter 10 — Deployment, recovery, and acceptance

Complete 10.1–C.2. The Kubernetes TPC-H exercise is an independent smoke test, not proof of a distributed EMAP deployment. The [Kubernetes validation workflow](.github/workflows/kubernetes-smoke-validation.yml) uses Helm chart 1.45.0 and Trino 484. Discover the coordinator and worker deployments by Helm instance and component labels, rather than assuming a deployment name:

```bash
kubectl -n emap-lab get deployments -l app.kubernetes.io/instance=emap-query
```

The validated chart generated deployment names `emap-query-trino-coordinator` and `emap-query-trino-worker`. Verify readiness and registered Trino nodes before running the TPC-H queries. Source `operations/dc_all.sh` after prerequisites exist. Copy `operational_checks.template.json` into the actual report directory and populate the run ID and checks only after execution and review. Record paths and SHA-256 hashes of real artifacts.

Use a fresh EMAP report directory. The `accepted.json` evidence includes `gold_sha256`, `governance_release.json` inherits that digest, and the AI evidence includes the run ID and digest. Earlier reports cannot authorize the current acceptance gate. A quiesced coordinated catalog/object restore into fresh volumes passed in a separate [recovery and operations validation workflow](.github/workflows/recovery-operations-validation.yml). This does not replace the evidence required for the actual final run. Keep the live release and cutover gate blocked until its required same-run evidence and operator review exist.

## Verification status

The earlier technical review used Python 3.12 rather than the intended Python 3.11 runtime and recorded source and configuration checks, 24 simulated release regression tests, four SQLite recovery tests using simulated Kafka transport, and the synthetic sales fixture contract. The subsequent GitHub Actions exercises added live laboratory evidence:

| Validation area | Result within tested scope |
| --- | --- |
| PostgreSQL baseline warehouse | Passed; two baseline tests |
| Open lakehouse | Passed; persisted result after service recreation |
| Batch processing and dbt | Passed; three models, 12 tests and deliberate rejection |
| Kafka and Debezium | Passed; broker restart, deduplication and bounded CDC reconciliation |
| Flink | Passed; event-time windows, late event, savepoint and retained-checkpoint recovery |
| Airflow | Passed; 12 successful tasks, release acceptance and controlled quarantine |
| Governance and security | Passed; scoped access, masking, TLS and nine correlated audit events |
| BI and AI-ready delivery | Passed; Superset chart-data API, snapshot-pinned retrieval and revocation |
| Backup, recovery and monitoring | Passed; 210 restored objects, 12 post-restore dbt tests and Prometheus scrape |
| Kubernetes | Passed; one coordinator, two workers and TPC-H tiny SQL checks |

See [the consolidated live laboratory validation report](LIVE_VALIDATION.md) for measured results, evidence archive hashes, and precise scope. The [Actions page](https://github.com/xtovadking/modern-analytics-engineering/actions) provides the workflow history.

The [earlier technical verification report](FINAL_TECHNICAL_VERIFICATION.md), [recorded checks](FINAL_CHECKS.log), and [artifact reference register](ARTIFACT_REFERENCE_STATUS.tsv) describe the prior static and simulated review. They are historical records and should be read alongside the newer live validation report.

Continuous CDC materialization, persistent Airflow scheduler operation, production security and automatic release promotion, independently verified end-to-end lineage, real CDC-derived feature history, live model inference, production performance and recovery objectives, high availability, and distributed EMAP deployment remain outside the established test scope. A validator can verify evidence consistency and file integrity, but it cannot establish that a manually attested operation really occurred. Never replace unperformed checks with placeholder PASS records.

## Support and feedback

Use the repository's [Issues](https://github.com/xtovadking/modern-analytics-engineering/issues) tab to report reproducible errors. Include the chapter and section number, relevant file path, runtime versions, commands executed, and sanitized error output. Never include passwords, tokens, secret keys, or sensitive datasets.

## License and Copyright

The original companion source code, code examples, and software configurations are licensed under the [MIT License](LICENSE).

The book, manuscript, cover artwork, illustrations, and non-code book content remain separately protected by copyright.

Copyright © 2026 Xto Vadking. All rights reserved for the book and its non-code content.

Third-party software remains subject to its respective licensing terms.

---

Companion resources for *Modern Analytics Engineering* — Xto Vadking.

## XTOV Engineering Newsletter

Build Better AI Systems. Join our free weekly newsletter for practical AI engineering, intelligent automation, data engineering, AI agents, and production-ready systems.

**[Subscribe for free](https://xtov-engineering.kit.com/newsletter)** · [Visit the newsletter website](https://xtov-engineering.kit.com/profile)
