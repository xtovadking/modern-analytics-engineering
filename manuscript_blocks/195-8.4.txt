import json
import sys
from pathlib import Path

root = Path(sys.argv[1])

def load(path):
    return json.loads(Path(path).read_text())

accepted = load(root / "accepted.json")

if accepted["status"] != "accepted" or (root / "quarantine.json").exists():
    raise RuntimeError("Execution is not approved")

manifest = load(root / "dbt-build/manifest.json")
nodes = {**manifest["sources"], **manifest["nodes"]}

def identity(key):
    node = nodes[key]

    if node["resource_type"] == "source":
        name = node["identifier"]
    elif node["config"].get("materialized") == "ephemeral":
        return key
    else:
        name = node["alias"]

    return ".".join([node["database"], node["schema"], name])

edges = []

for key, node in manifest["nodes"].items():
    if node["resource_type"] == "model":
        for parent in manifest["parent_map"][key]:
            edges.append([identity(parent), identity(key)])

report = {
    "declared_edges": load("governance/lineage_declared.json"),
    "dbt_edges": edges,
    "gold_evidence": accepted["gold_evidence"],
    "run_id": accepted["run_id"],
    "dbt_invocation_id": manifest["metadata"]["invocation_id"]
}

(root / "lineage.json").write_text(json.dumps(report, indent=2))
