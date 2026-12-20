# Modern Analytics Engineering — EMAP Companion Repository

Official companion resources for *Modern Analytics Engineering* by **Xto Vadking**.

The Enterprise Modern Analytics Platform (EMAP) is a progressive, hands-on engineering project spanning warehouse modernization, open lakehouse storage, batch processing, distributed SQL, event ingestion, stream processing, orchestration, governance, business intelligence, and AI-ready analytics.

> **Implementation status:** This is an educational reference implementation for an isolated laboratory environment. Source checks, fixture tests, and simulated recovery tests have been completed; full live service integration, security validation, benchmarking, and coordinated disaster recovery have not. Do not treat the lab as a production-certified deployment.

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

This provisioner is syntax-checked but not live-tested. If a grant fails, investigate the role and privilege; do not substitute writer credentials. Copy the base Trino configuration and apply `infra/trino/secure_templates/` (append the new `config.properties` settings rather than overwriting the base file). Create certificates and password files according to the chapter.

Inspect the actual Trino container user:

```bash
docker run --rm --entrypoint id trinodb/trino:484
```

Confirm that the container identity can traverse the configuration directory and read the secret files with appropriate ownership and permissions (0600 owner or 0640 correct group). Never make secrets world-readable. Keep internal writer endpoints inside the trusted local boundary. Inspect audit events from actual access probes. Suspend the consumer interface for candidate builds: automatically enforced online publication remains unresolved.

### Chapter 9 — BI and AI data delivery

In 9.1–9.5, install Superset in its own virtual environment, remap charts to `sales_metrics_v1`, create the BI and AI reader identities, and capture the actual delivery artifacts. The feature history in this lab is synthetic, not a live CDC revision history. Include the feature snapshot export required by the verifier.

### Chapter 10 — Deployment, recovery, and acceptance

Complete 10.1–C.2. The Kubernetes TPC-H exercise is an independent smoke test, not proof of a distributed EMAP deployment. Source `operations/dc_all.sh` after prerequisites exist. Copy `operational_checks.template.json` into the actual report directory and populate the run ID and checks only after execution and review. Record paths and SHA-256 hashes of real artifacts.

Use a fresh EMAP report directory. The `accepted.json` evidence includes `gold_sha256`, `governance_release.json` inherits that digest, and the AI evidence includes the run ID and digest. Earlier reports cannot authorize the current acceptance gate. A coordinated catalog/object restore remains unverified. Keep the live release and cutover gate blocked until the required evidence exists.

## Verification status

The documented local review observed:

| Check | Result |
| --- | --- |
| Named-source compilation and static shell/YAML/JSON review | Passed within the tested scope |
| Release regression suite | 24 passed; simulated evidence and validation |
| Consumer recovery suite | 4 passed; SQLite storage with simulated Kafka transport |
| Sales fixture contract | Passed; 45.00 expected fixture revenue |
| Live PostgreSQL integration, full service startup, distributed execution, security probes, performance, and recovery | Not verified |

The local review used Python 3.12 rather than the intended Python 3.11 runtime. Dependency resolution, live connector grants, real Kafka/Debezium/Flink processing, production encryption, automatic access isolation and release promotion, observed end-to-end lineage, actual CDC-derived features, distributed EMAP deployment, and coordinated recovery still require validation.

See the [technical verification report](FINAL_TECHNICAL_VERIFICATION.md), [recorded checks](FINAL_CHECKS.log), and [artifact reference register](ARTIFACT_REFERENCE_STATUS.tsv) for the detailed evidence and remaining work. A validator can verify evidence consistency and file integrity, but it cannot establish that a manually attested operation really occurred. Never replace unperformed checks with placeholder PASS records.

## Support and feedback

Use the repository's **Issues** tab to report reproducible errors. Include the chapter and section number, relevant file path, runtime versions, commands executed, and sanitized error output. Never include passwords, tokens, secret keys, or sensitive datasets.

## License and Copyright

The original companion source code, code examples, and software configurations are licensed under the [MIT License](LICENSE).

The book, manuscript, cover artwork, illustrations, and non-code book content remain separately protected by copyright.

Copyright © 2026 Xto Vadking. All rights reserved for the book and its non-code content.

Third-party software remains subject to its respective licensing terms.

---

Companion resources for *Modern Analytics Engineering* — Xto Vadking.
