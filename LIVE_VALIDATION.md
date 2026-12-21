# EMAP Live Laboratory Validation

**Validation date:** 20 December 2026  
**Status:** All ten planned validation areas passed within their documented laboratory scope.  
**Project:** *Modern Analytics Engineering* — Enterprise Modern Analytics Platform (EMAP), companion repository by Xto Vadking.

This report supplements the earlier `FINAL_TECHNICAL_VERIFICATION.md` and `FINAL_CHECKS.log`. Those files describe the earlier static and simulated review, when Docker was unavailable. Subsequent GitHub Actions executions exercised live services in disposable environments. This report records the observed results; it does not retrospectively change the scope of the earlier review.

## Validation results

| Area | Observed result | Scope |
| --- | --- | --- |
| [Core / PostgreSQL](.github/workflows/emap-validation.yml) | PostgreSQL container healthy; baseline loaded; two contract/integration tests passed. | Disposable warehouse and synthetic fixture. Earlier source checks, 24 release regression tests and four SQLite replay tests were simulated or local, not separate live production tests. |
| [Open lakehouse](.github/workflows/lakehouse-validation.yml) | Spark, Polaris, RustFS and Trino exercised; expected three order lines and 45.00 completed revenue; result persisted after service recreation. | Initial laboratory lakehouse. |
| [Batch and dbt](.github/workflows/batch-dbt-validation.yml) | Spark batch processing and historical product dimension; three dbt models and 12 tests passed. Deliberate rejection observed; all 12 tests passed again after removing the forced-failure test. | Controlled fixture and quality gate. |
| [Kafka and CDC](.github/workflows/kafka-cdc-validation.yml) | Two delivered messages, two committed offsets and one unique event in replay test; broker restarted; Debezium CDC/outbox exercised; three reconciled order lines, 45.00 revenue. | Bounded reconciliation, not a continuously maintained Iceberg sink. |
| [Flink](.github/workflows/flink-recovery-validation.yml) | Two expected windows, one late event, savepoint recovery and retained-checkpoint recovery verified. | Controlled stream and state recovery, not distributed disaster recovery. |
| [Airflow](.github/workflows/airflow-integration-validation.yml) | 12 successful pipeline stages; accepted release, intentional fixture outage and quarantine; CDC publication read-back; three dbt models and 12 tests; 45.00 revenue. | Real task execution via `airflow dags test`, not continuous scheduler/executor operation. |
| [Governance and security](.github/workflows/governance-security-validation.yml) | Real TLS/password and reader-access probes; masking, scoped object access and nine correlated audit events (five successful, four denied); automated governance evidence generated. | Isolated laboratory security and audit checks, not penetration testing or production human approval. |
| [BI and AI-ready delivery](.github/workflows/bi-ai-delivery-validation.yml) | Superset 6.1.0 chart-data API returned two completed orders and 45.00 revenue through a governed reader; snapshot-pinned retrieval, revoked-release denial and point-in-time synthetic feature records verified. | Live chart API and governed AI-ready retrieval, not production dashboard authorization or actual model inference. |
| [Recovery and operations](.github/workflows/recovery-operations-validation.yml) | Fresh PostgreSQL and object-storage volumes restored; all 210 object hashes matched, gold snapshot IDs preserved, revenue 45.00, 12 dbt tests passed; live Prometheus scrape succeeded. | Quiesced logical backup and restore in the disposable lab, not production disaster-recovery certification. |
| [Kubernetes](.github/workflows/kubernetes-smoke-validation.yml) | kind v0.30.0; Trino Helm chart 1.45.0, Trino 484; one ready coordinator and two ready workers; three active nodes; TPC-H tiny nation and orders counts were 25 and 15,000. Values file and runtime node evidence digests matched. | Independent single-host Kubernetes TPC-H smoke test, not a complete Kubernetes deployment of EMAP. |

## Measured operations and recovery observations

The coordinated restore used separate source and target Compose projects and volumes, quiesced writers, a logical database backup, object bytes and manually recreated lab login roles. The evidence recorded 210 restored objects totaling 949,904 bytes. The restore test recorded 31 seconds of elapsed time; this is not an established operational recovery time objective or recovery point objective.

A separate compaction experiment on 10,000 synthetic rows preserved the overall amount of 100,000.00 and the selected day's amount of 10,000.00. The data file count changed from 100 to 10, and storage bytes from 75,392 to 21,232. A single CLI wall-clock sample changed from 1,319 ms to 1,138 ms, including startup overhead. No general performance improvement, production throughput or latency target is established by these measurements.

Prometheus recorded `up = 1` and 5,919 scraped samples from the recovered internal Trino endpoint. This establishes a successful lab scrape, not production secure monitoring or alert delivery.

## Evidence provenance

The core PostgreSQL result was observed in the [GitHub Actions job log](https://github.com/xtovadking/modern-analytics-engineering/actions/runs/50658162242/job/156314741833). The subsequent results were reviewed using the supplied GitHub Actions evidence archives. The SHA-256 values below identify the specific archives reviewed, rather than asserting that artifacts retained by GitHub will always be downloadable.

| Evidence archive | SHA-256 |
| --- | --- |
| `emap-airflow-integration-evidence.zip` | `d51ffb65a8d27f2c80c53c375e294efa6051cc64016330e707336a4001c96931` |
| `emap-batch-dbt-evidence.zip` | `489de6af60c92d135dfd947139600b9895234d317e20d152d316464c7c5728bd` |
| `emap-bi-ai-delivery-evidence.zip` | `f29cebf001e839ad462b718fa7d2dcd882e0d6b3fe3b99707130444e6aa3ff7d` |
| `emap-flink-recovery-evidence.zip` | `5ee0cf249e3508d3b70736045c67b6f7414656eb592d52162067c759c42d0da1` |
| `emap-governance-security-evidence.zip` | `27b8fc98a1d4d10da640c5233a40913ea1b7f9b82a0ddcaeb604595a81045193` |
| `emap-kafka-cdc-evidence.zip` | `946ab987e1b04bfcbd935e9bdbceeba70881c63f4d3ec01ef40013606ede39cb` |
| `emap-kubernetes-smoke-evidence.zip` | `b11c34915ae6d113a89ec512caa599f4d99115aa49ea349641ffa2b3243f3163` |
| `emap-lakehouse-evidence.zip` | `92d6f2b75f52d0586cb2e42e5a7ccef5d7f1ac3f2d74e1855417575e866557fd` |
| `emap-recovery-operations-evidence.zip` | `77a50f3725fb1970928c6681a6af7258b35f7b923cee14183e28622368947015` |

## Remaining scope and release integrity

The ten areas were validated through separate workflows, some of which also exercised multiple EMAP services together. They do not constitute a single final capstone acceptance run or a production certification. The final release gate must still be evaluated using actual same-run evidence and any required operator review; these archives must not be substituted for missing evidence in an operational acceptance report.

Continuous CDC-to-Iceberg materialization, real CDC-derived feature history, persistent scheduler operation, production-grade encryption and identity management, automatically enforced online release promotion, independently demonstrated end-to-end lineage, browser-level dashboard authorization, production model inference, production-scale performance, high availability, continuous replication and point-in-time recovery, secure alert delivery, and full multi-host or cloud Kubernetes deployment are not established by these exercises.

For use with the book, retain all workflow-specific instructions and consult the actual workflow source when applying the demonstrated dependency pins, virtual BI dataset, audit event decoding, and Kubernetes resource discovery corrections. Never replace unperformed checks with placeholder PASS records.
