# Modern Analytics Engineering — Correction Prompts and Verification Register
Author: Xto Vadking. Source: Modern Analytics Engineering(2).docx (byte-for-byte identical to audited revision 1). Revised file preserves the 70 approved subchapters, 10 chapters, 3 appendices, original title, 30 tables and 10 diagram assets.

**Status key:** Applied = manuscript and named companion implementation changed, with local validation where possible. Partial = meaningful correction implemented, but remaining runtime or full-scope work is explicitly identified. Blocked = an actual service or source artifact is needed; do not mark passed based on prose or simulated output.

All prompts are limited to two subchapters. The five fields under each prompt are exact requested changes, artifacts, integration dependencies, acceptance criteria, and material to retain. Technical examples not implicated in an audit finding remain unchanged.

## Critical priority

### 1. P.3 and P.4 — Establish reproducibility (Partial)
- Changes: Initialize the complete directory structure; introduce the explicit Java 17 Spark tag; record prerequisite commands and clarify the companion's validation scope. Reconstruct the named project files, preserve numbered instructional fragments, and exclude secrets and generated reports.
- Artifacts: versions.env, requirements/dev.txt, requirements/lakehouse.txt, requirements/streaming.txt, requirements/dbt.txt, operations/preflight.sh, README.md, tests/test_release_regressions.py.
- Dependencies: Linux/WSL2, Python 3.11, Docker Compose, GNU Make, curl, jq, OpenSSL, htpasswd; optional workshop tools only.
- Verification: Full fresh environment installation, lock generation and dependency/image resolution still blocked; local Python syntax and gate tests completed. No fabricated lockfiles.
- Retain: Existing three-line fixture, 45.00 revenue invariant and repository-relative test path.

### 2. 2.2 and 2.3 — Correct runtime compatibility (Applied; live test pending)
- Changes: Replace Java 11 variant with spark:3.5.8-java17-python3; verify Java runtime explicitly; retain Spark 3.5.8/Iceberg 1.12.0 and PostgreSQL JDBC artifact.
- Artifacts: versions.env, compose.lakehouse.initial.yaml, compose.lakehouse.yaml, processing/lakehouse/session.py, create_tables.py.
- Dependencies: Polaris 1.9.1 REST realm, persistent PostgreSQL catalog, RustFS bucket, scoped storage user, Scala 2.12 artifacts.
- Verification: Java 17 tag exists in Docker official catalog. Execute image pull, java -version, authenticated catalog creation, table write/read, storage persistence and cross-engine smoke test. Live results unavailable.
- Retain: REST bootstrap, S3 bucket, Spark SQL creation and Decimal fixture checks.

### 3. 3.1 and 3.5 — Normalize PostgreSQL ingestion (Applied; live test pending)
- Changes: Move read_postgres() and normalized line/order JOIN into first ingestion lesson; select order_date and order_status from source.orders, grant SELECT before first run, compare only CSV columns, and remove hardcoded date.
- Artifacts: processing/lakehouse/batch_io.py, ingest_batch.py, verify_batch.py, compose.lakehouse.yaml.
- Dependencies: 1.3 source schemas, PostgreSQL JDBC, emap_ingest password, staged products JSON, persistent Bronze/Silver/Gold catalogs.
- Verification: Three unique rows and revenue 45.00; full transaction-level EXCEPT ALL reconciliation and Gold aggregate. Python syntax passed; database execution pending.
- Retain: independent CSV reconciliation, enrichment workflow and migration verification.

### 4. 7.3 and 7.4 — Fail-closed quality gate (Applied; publication isolation partial)
- Changes: Assemble final DAG/dispatcher; unique run directory and marker; reject reused or quarantined executions; enforce fresh dbt/CDC/Gold reports, all fields and counts, expected date, exact revenue, positive snapshot IDs; invalidate approval on quarantine.
- Artifacts: orchestration/run_emap.sh, dags/emap_batch_pipeline.py, quality_gate.py and tests/test_release_regressions.py.
- Dependencies: 3.5 baseline verification, 4.5 dbt acceptance SQL/results, 5.5 CDC export, Airflow run ID.
- Verification: Positive fixture passed; malformed revenue, missing columns, stale report, bad snapshot and quarantined reports rejected locally. Airflow execution and actual consumer isolation pending.
- Retain: original dbt dependency graph, restricted dispatcher, failure-dependent quarantine and unique evidence paths.

### 5. 8.2 and 8.5 — Read-only access and governed release (Partial)
- Changes: Separate Polaris and object-store reader credentials; provision documented read privileges; persist the internal shared secret; check full schema, denial, masking, authentication and operator-reviewed audit capture before approval; hash policy, contract and audit; suspend consumer access during candidate builds.
- Artifacts: governance/provision_reader.sh, infra/lakehouse/storage_reader_policy.json, compose.security.yaml, secure_templates, governance/approve_product.py.
- Dependencies: 2.5 bucket-scoped writer setup, Trino 484 secure config, analyst/steward identities, 7.4 acceptance, 8.4 lineage, Kafka audit.
- Verification: Static syntax only; execute reader SELECT and forbidden write, cert/password mount checks, negative authentication, mask, audit and revocation gates. Actual role grants and automatic online release enforcement remain blocked.
- Retain: TLS certificate verification, group policies, analyst/steward distinction and masked identifiers.

### 6. 9.4 and 9.5 — Complete delivery reconciliation (Applied; live test pending)
- Changes: Bind AI evidence to accepted run, contract/policy hashes, approved snapshots and revocation; capture BI reporting date; require complete single-row results plus all feature identifiers, dates, counts, revenues and feature snapshot; stop on export failures.
- Artifacts: analytics/ai/retrieve_sales.py, analytics/verify_delivery.py, governance/query_secure.py, feature_snapshot.csv and delivery-current.csv (generated).
- Dependencies: 8.5 approved release, 9.2 versioned view, 9.3 point-in-time fixture, Trino reader access.
- Verification: Good evidence passed; conflicting dates/extra records, keyless features, missing feature snapshot and revoked release rejected. Verify actual BI display and live retrieval separately.
- Retain: parameterized date predicate, bounded interval, no-evidence handling and vendor-neutral metadata-aware retrieval.

### 7. 10.4 and 10.5 — Gated cutover (Partial)
- Changes: Replace unconditional route copy with activate_route.py; check full C.1 validation and fresh warehouse/lakehouse results before atomic replacement. Use explicit report-directory identity. Reuse assembled services and health checks.
- Artifacts: operations/read_sales.py, activate_route.py, dc_all.sh, both route definitions, compose files.
- Dependencies: validated warehouse, approved report, 9.5 delivery, C.1 recovery and operational evidence.
- Verification: Empty and incomplete evidence rejected by release gate. Full fresh-stack initialization, end-to-end verification and synchronized legacy rollback remain blocked; do not switch on unverified evidence.
- Retain: controlled routing abstraction and synchronized legacy rollback conditions.

### 8. C.1 and C.2 — Final release proof (Applied; full test pending)
- Changes: Require matching accepted run and release, contract/policy/audit hashes, actual nonempty reconciled results, stream windows and late evidence, and operation-specific reviewed evidence with hashes. Leave every operational check unverified by default.
- Artifacts: operations/validate_release.py, verify_stream.py, operational_checks.template.json, tests/test_release_regressions.py.
- Dependencies: all capstone deliverables, actual checkpoint restoration, isolated lakehouse restore, authorized access, dashboard, freshness and performance evidence.
- Verification: Locally reproduce rejection of empty migration results; missing/failing operational artifacts block approval. Run full release positive test only after real operational evidence is available.
- Retain: JUnit output, post-restart query comparison, incident response and recovery runbooks.

## High priority

### 9. 1.3 and 1.5 — Protect destructive initialization (Applied)
- Changes: Require --reset-fixture even for direct execution; verify local database identity, reject publications or logical slots and serialize reset with advisory transaction lock.
- Artifacts: ingestion/load_baseline.py, Makefile.
- Dependencies: disposable local EMAP database and 3-row fixture.
- Verification: Parse syntax and run negative flag/active-replication tests on disposable PostgreSQL; live DB pending.
- Retain: transactional refresh, source and warehouse schemas, baseline pytest and SQL plans.

### 10. 3.3 and 3.4 — Incremental and measurable processing (Partial)
- Changes: Reject gaps in contiguous committed changes; preserve single-change-per-product transaction limitation; capture repeated Spark benchmark timing and execution plans in a report.
- Artifacts: processing/lakehouse/increment_products.py, benchmark_spark.py, reports/spark_benchmark.txt (generated).
- Dependencies: Bronze product snapshots, Iceberg MERGE, local Spark.
- Verification: Execute rerun, missing-ID rejection and old/new performance comparison. Multiple changes for the same product in one batch and historical late revisions remain explicitly unsupported; no measured timings supplied.
- Retain: SCD2 intervals, atomic close/insert, skewed 300,000-row workload and numerical equivalence.

### 11. 4.3 and 4.5 — Incremental dbt lab (Partial)
- Changes: Add separate opt-in MERGE model with stable line key; do not change default Gold fact materialization; explain full input scan and absence of hard-delete propagation.
- Artifacts: transformations/dbt/models/labs/sales_line_incremental.sql, existing dbt project and tests.
- Dependencies: dbt-trino 1.11.0, Trino 484 Iceberg, stg_order_lines.
- Verification: Run initial build and rerun with incremental_lab=true; validate unique lines and controlled update. Live compilation and atomic multi-table publication unresolved.
- Retain: dimension history join, existing model/tests, snapshot refs, original fact and daily metrics.

### 12. 5.3 and 5.5 — CDC materialization (Partial)
- Changes: Check source within repeatable-read cutoff, replace optimization-removable assertions, export bounded replay current state, create representative reconciled Iceberg table.
- Artifacts: streaming/reconcile_cdc.py, processing/lakehouse/publish_cdc_state.py, datasets/staged/cdc_order_lines.json (generated).
- Dependencies: 5.3/5.4 connector and outbox, PostgreSQL source frozen during reconciliation, retained Kafka history, Spark reader.
- Verification: Execute controlled cancel/restore and exact materialization check; live continuous propagation, multiple cutoffs and actual delete exercise remain pending.
- Retain: retained CDC replay reconstruction, decimal normalization and independent source comparison.

### 13. 6.3 and 6.5 — Durable late evidence and replay validation (Partial)
- Changes: Replace validation print-only late sink with isolated Kafka topic; validate exact window start/end keys and all counts; capture late event identity and require actual restoration evidence.
- Artifacts: streaming/flink/order_windows*.sql, iceberg_validation_sink.sql, operations/verify_stream.py.
- Dependencies: Flink 1.20.6, Kafka connector and Iceberg runtime, fresh validation topic and table, state mount.
- Verification: Local simulated good/bad stream reports passed/rejected; actual EXPLAIN, state eviction, savepoint and checkpoint trials pending. Conflicting payload detection across windows remains unresolved.
- Retain: watermark policy, window dedup, initial/late/resume controlled sequence and deterministic upsert keys.

### 14. 7.1 and 7.2 — Schedule and stage (Applied; live test pending)
- Changes: Add optional EMAP_BATCH_SCHEDULE, retain manual default, stage product HTTP response as first task, bound request and atomically replace; retain catchup=False and max_active_runs=1.
- Artifacts: orchestration/airflow_env.sh, run_emap.sh, dags/emap_batch_pipeline.py.
- Dependencies: fixture server, Airflow 3.1.8, metadata DB and earlier processing services.
- Verification: shell and Python syntax passed; schedule, failed download, backfill and actual freshness need runtime evidence.
- Retain: manual development runs, explicit DAG tasks and local executor.

### 15. 8.3 and 8.4 — Evidence-scoped lineage (Partial)
- Changes: Bind lineage to actual run ID, dbt invocation ID and approved Gold snapshots; approval rejects mismatched lineage. Keep authentication/audit/retention caveats. Do not invent at-rest encryption.
- Artifacts: governance/build_lineage.py, lineage_declared.json and actual manifests; audit files.
- Dependencies: accepted run, dbt artifacts, authenticated Trino, Kafka audit topic.
- Verification: Run live lineage and compare dependencies and recorded snapshots. Full execution-observed cross-engine lineage, encryption-at-rest and legal retention validation remain blocked.
- Retain: distinction between declared and observed dbt relationships, masking and Kafka retention example.

### 16. 9.2 and 9.3 — Semantic and temporal consistency (Partial)
- Changes: Explicitly remap dashboard charts to the versioned view and validate all feature keys/counts in 9.5. Preserve synthetic bitemporal fixture and state its scope.
- Artifacts: governance/semantic/sales_metrics_v1.sql/json, analytics/features/product_features_v1.sql, analytics/verify_delivery.py.
- Dependencies: Trino, Superset, approved Gold, temporal history fixture.
- Verification: Local keyed fixture checks pass; actual Superset metric synchronization and CDC-derived multi-product feature history remain open.
- Retain: additive metric definitions, weighted average logic, effective/availability date distinction and expected point-in-time values.

### 17. 10.1 and 10.2 — Monitoring and deployment scope (Partial)
- Changes: Explicitly scope Kubernetes to distributed TPC-H validation; operational prerequisite/CI preflight, noninteractive probe with protected credential, timeout, nonzero exit on incorrect or slow result.
- Artifacts: operations/preflight.sh, monitoring/probe_analytics.py, compose.monitoring.yaml, Kubernetes chart values.
- Dependencies: protected BI credentials, Trino secure endpoint, Prometheus, optional Helm/Kubernetes.
- Verification: static syntax only; exercise correct/incorrect query and timeout, measure actual SLO; distributed EMAP lakehouse, automated CI/CD and cross-service monitoring remain blocked.
- Retain: actual Helm rendering commands, TPCH smoke query, Prometheus config and SLO table.

### 18. 10.3 — Disaster recovery scope (Partial/blocker)
- Changes: Preserve existing PostgreSQL-only restoration; abort incomplete benchmark batches; mark coordinated catalog/object/stream recovery unverified and a mandatory release gate rather than imply recovery.
- Artifacts: analytics/performance/lakehouse_benchmark.sql, backup/restore commands and operational_checks.template.json.
- Dependencies: isolated target DB, actual Iceberg snapshot and object versions, Polaris state, Kafka/Flink recovery evidence.
- Verification: Need isolated real catalog/object restore and actual RPO/RTO/performance measurements. No execution environment to demonstrate those; release remains blocked.
- Retain: small-file lab, compaction checks, logical PostgreSQL restore and comparison.

## Medium priority

### 19. P.1 and P.2 — Scope accuracy (Applied)
- Changes: Restrict implemented EMAP requirements to sales/order/product domain; distinguish future customer/inventory/shipment extensions and lab evidence from certification.
- Artifacts: original Word preface and README.
- Dependencies: actual project scope.
- Verification: title and locked sections unchanged; no claim that absent domains are implemented.
- Retain: intermediate-to-advanced audience and architecture roadmap.

### 20. 2.1 and 6.1 — Diagram precision (Partial)
- Changes: Clarify Iceberg manifest-list and watermark-lateness relationships in the existing diagram captions; preserve all ten graphics per user instruction.
- Artifacts: two revised captions and all original diagram assets.
- Dependencies: Iceberg v2 metadata semantics; 6.3 strict watermark policy.
- Verification: all ten original images retained; graphical insertion of the manifest-list node and an explicit event-time axis remains a future illustration correction rather than a false claim of replacement.
- Retain: original visual style and placement.

### 21. A.1 and A.2 — Registry and navigation (Applied with runtime checks pending)
- Changes: Synchronize Java 17 registry and retain versioned command references; expose all six appendix subchapters in Word TOC and refresh page references.
- Artifacts: versions.env, appendix text, native Word headings and TOC entries.
- Dependencies: all revised chapter artifacts.
- Verification: compare 70 headings, 30 tables, 10 diagrams and actual rendered page references. Final dependency and command integration still needs full execution.
- Retain: approved appendix section numbers and names.

## Publication gate
The local 13-test regression suite corrects reproduced validation defects, not full operational readiness. Docker was unavailable. Full deployment, scoped credential integration, replay and isolated restoration, actual benchmark/SLO data, and approved consumer isolation remain publication blockers. The manuscript is a technical correction revision and not a release-ready or independently production-certified book.
