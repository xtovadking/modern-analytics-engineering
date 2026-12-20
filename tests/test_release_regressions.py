"""Local simulated evidence tests; no live service claims."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import shutil
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"order_date": "2026-01-01", "line_count": "3",
            "completed_line_count": "2", "completed_order_count": "2",
            "completed_revenue": "45.00", "dimension_snapshot": "101",
            "fact_snapshot": "102", "metrics_snapshot": "103"}

class Gates(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.r = self.root / "report"; self.r.mkdir()
        self.put("run_started.json", {"run_id": "test-fixture"})
        self.put("cdc.json", {"status": "passed", "completed_revenue": "45.00",
                             "rows": 3, "partition_watermarks":{"topic:0":3}})
        (self.r/"cdc_publish.txt").write_text("EMAP_CDC_PUBLISH=verified\n")
        required = ["reconcile_daily_sales","product_history_integrity","fixture_gold_contract"]
        for stage in ("dbt-build","dbt-test"):
            (self.r/stage).mkdir()
            self.put(stage+"/run_results.json",{"results":[{"status":"pass","unique_id":"test.emap."+n} for n in required]})
        self.gold(EXPECTED)

    def tearDown(self):
        self.temp.cleanup()

    def put(self, name, value):
        (self.r/name).write_text(json.dumps(value))
    def get(self,name):
        return json.loads((self.r/name).read_text())
    def gold(self,row):
        with (self.r/"gold.csv").open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=row.keys());w.writeheader();w.writerow(row)

    def run_script(self, path, *args, ok=True, cwd=ROOT):
        result=subprocess.run([sys.executable,str(ROOT/path),*map(str,args)],
                              env={**os.environ,"EMAP_RUN_DIR":str(self.r)},
                              cwd=cwd,text=True,capture_output=True)
        self.assertEqual(result.returncode==0,ok,result.stdout+result.stderr)

    def gate(self, ok=True):
        self.run_script("orchestration/quality_gate.py",ok=ok)
    def deliver(self, ok=True):
        self.run_script("analytics/verify_delivery.py",self.r,ok=ok)
    def prepare_delivery(self):
        self.gate()
        self.put("governance_release.json",{"status":"governance_approved",
                 "run_id":"test-fixture","product":"daily_sales","version":"1.0.0",
                 "snapshot_evidence":EXPECTED,"gold_sha256":self.get("accepted.json")["gold_sha256"]})
        self.put("bi_metrics.json",[["2026-01-01",2,"45.00"]])
        self.put("ai_evidence.json",{"status":"retrieved","product":"daily_sales",
                 "contract_version":"1.0.0","snapshot_id":"103","run_id":"test-fixture",
                 "gold_sha256":self.get("accepted.json")["gold_sha256"],"records":[["2026-01-01",2,"45.00"]]})
        (self.r/"delivery-current.csv").write_bytes((self.r/"gold.csv").read_bytes())
        (self.r/"features.csv").write_text("product_id,as_of_date,completed_lines_7d,completed_revenue_7d\n"+
                 "\n".join(f"1001,2026-01-0{i},{n},{v}" for i,n,v in [(2,0,0),(3,1,30),(4,1,30),(5,0,0),(6,1,30)])+"\n")
        (self.r/"feature_snapshot.csv").write_text("snapshot_id\n104\n")

    def test_good_gold(self):
        self.gate();self.assertEqual(self.get("accepted.json")["gold_evidence"],EXPECTED)
    def test_bad_revenue(self):
        self.gold({**EXPECTED,"completed_revenue":"999"});self.gate(False)
        self.assertFalse((self.r/"accepted.json").exists())
    def test_missing_columns(self):
        self.gold({"metrics_snapshot":"103","completed_revenue":"45.00"});self.gate(False)
    def test_stale_gold(self):
        os.utime(self.r/"gold.csv",(1,1));self.gate(False)
    def test_bad_snapshot(self):
        self.gold({**EXPECTED,"metrics_snapshot":"0"});self.gate(False)
    def test_quarantine(self):
        self.put("quarantine.json",{});self.gate(False)
    def test_good_delivery(self):
        self.prepare_delivery();self.deliver()
    def test_wrong_dates_and_extra_rows(self):
        self.prepare_delivery();self.put("bi_metrics.json",[["1900-01-01",2,"45"],["1900-01-02",999,"999"]]);self.deliver(False)
    def test_wrong_features(self):
        self.prepare_delivery();(self.r/"features.csv").write_text("completed_revenue_7d\n0\n30\n30\n0\n30\n");self.deliver(False)
    def test_missing_snapshot(self):
        self.prepare_delivery();(self.r/"feature_snapshot.csv").unlink();self.deliver(False)
    def test_invalid_release_governance(self):
        self.prepare_delivery();self.put("governance_revoked.json",{});self.deliver(False)
    def test_stream_good_bad(self):
        (self.r/"stream_windows.csv").write_text("window_start,window_end,event_count,completed_events,cancelled_events\n2026-01-01 12:00:00,2026-01-01 12:01:00,3,2,1\n2026-01-01 12:01:00,2026-01-01 12:02:00,2,1,1\n")
        self.put("stream_late.json",{"event_id":"validation-late","event_type":"order.completed","event_ts":"2026-01-01 12:00:20"});self.run_script("operations/verify_stream.py",self.r)
        self.put("stream_late.json",{"event_id":"wrong"});self.run_script("operations/verify_stream.py",self.r,ok=False)
    def prepare_release(self):
        self.prepare_delivery()
        # Supply preceding checks so failure is specifically the empty migration report.
        for path in ["governance/contracts/daily_sales.json","infra/trino/secure/rules.json"]:
            p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text("{}")
        self.put("query-audit.json",{"simulated":True})
        release=self.get("governance_release.json")
        for k,p in {"contract_sha256":self.root/"governance/contracts/daily_sales.json",
                    "policy_sha256":self.root/"infra/trino/secure/rules.json",
                    "audit_sha256":self.r/"query-audit.json"}.items():
            release[k]=hashlib.sha256(p.read_bytes()).hexdigest()
        self.put("governance_release.json",release)
        (self.r/"post_restart_gold.csv").write_bytes((self.r/"gold.csv").read_bytes())
        expected = [["2026-01-01",2,"45.00"]]
        self.put("warehouse_delivery.json",expected)
        self.put("lakehouse_delivery.json",expected)
        for script in ["analytics/verify_delivery.py","operations/verify_stream.py"]:
            dst=self.root/script;dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/script,dst)
        (self.r/"stream_windows.csv").write_text(
            "window_start,window_end,event_count,completed_events,cancelled_events\n"
            "2026-01-01 12:00:00,2026-01-01 12:01:00,3,2,1\n"
            "2026-01-01 12:01:00,2026-01-01 12:02:00,2,1,1\n")
        self.put("stream_late.json",{"event_id":"validation-late","event_type":"order.completed","event_ts":"2026-01-01 12:00:20"})
        checks={}
        for name in ["checkpoint_restore","lakehouse_restore","authorization",
                     "freshness","dashboard","performance"]:
            artifact=self.r/(name+".txt")
            artifact.write_text("SIMULATED TEST FIXTURE; NOT LIVE EVIDENCE")
            checks[name]={"status":"passed","artifacts":[{
                "path":artifact.name,
                "sha256":hashlib.sha256(artifact.read_bytes()).hexdigest()}]}
        self.put("operational_checks.json",{"run_id":"test-fixture","checks":checks})
    def release(self,ok=True):
        self.run_script("operations/validate_release.py",self.r,ok=ok,cwd=self.root)
    def test_positive_simulated_release(self):
        self.prepare_release();self.release()
    def test_wrong_late_timestamp(self):
        self.prepare_release()
        self.put("stream_late.json",{"event_id":"validation-late","event_type":"order.completed",
                                     "event_ts":"2026-01-01 12:00:20+03:00"})
        self.release(False)
    def test_wrong_late_event_type(self):
        self.prepare_release()
        self.put("stream_late.json",{"event_id":"validation-late","event_type":"order.cancelled",
                                     "event_ts":"2026-01-01 12:00:20"})
        self.release(False)
    def test_empty_migration_rejected(self):
        self.prepare_release()
        self.put("warehouse_delivery.json",[]);self.put("lakehouse_delivery.json",[])
        self.release(False)
    def test_missing_cdc_materialization(self):
        (self.r/"cdc_publish.txt").unlink();self.gate(False)
    def test_wrong_cdc_materialization(self):
        (self.r/"cdc_publish.txt").write_text("failed");self.gate(False)
    def test_modified_gold_rejected_even_if_recovery_agrees(self):
        self.prepare_release()
        for name in ["gold.csv","post_restart_gold.csv","delivery-current.csv"]:
            (self.r/name).write_text("")
        self.release(False)
    def test_modified_gold_delivery_rejected(self):
        self.prepare_delivery()
        for name in ["gold.csv","delivery-current.csv"]:
            (self.r/name).write_text("wrong")
        self.deliver(False)
    def test_wrong_ai_run(self):
        self.prepare_delivery()
        ai=self.get("ai_evidence.json");ai["run_id"]="different"
        self.put("ai_evidence.json",ai);self.deliver(False)
    def test_unverified_recovery_rejected(self):
        self.prepare_release()
        checks=self.get("operational_checks.json")
        checks["checks"]["lakehouse_restore"]["status"]="unverified"
        self.put("operational_checks.json",checks);self.release(False)
    def test_modified_recovery_artifact_rejected(self):
        self.prepare_release()
        (self.r/"checkpoint_restore.txt").write_text("changed")
        self.release(False)
    def test_stale_recovery_artifact_rejected(self):
        self.prepare_release()
        os.utime(self.r/"lakehouse_restore.txt",(1,1));self.release(False)

if __name__=="__main__":
    unittest.main(verbosity=2)
