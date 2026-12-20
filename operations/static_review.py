"""Static verification of the companion. No live service operations."""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from collections import Counter

import yaml

ROOT = Path(__file__).resolve().parents[1]
files = [p for p in ROOT.rglob("*") if p.is_file()
         and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts]
archive = sorted((ROOT / "manuscript_blocks").glob("*.txt"))
class UniqueLoader(yaml.SafeLoader):
    pass

def unique_mapping(loader, node, deep=False):
    explicit = set()
    for key, value in node.value:
        if key.tag == "tag:yaml.org,2002:merge":
            continue
        k = loader.construct_object(key, deep=deep)
        if k in explicit:
            raise ValueError(f"Duplicate YAML key: {k}")
        explicit.add(k)
    return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)

UniqueLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping
)
counts = Counter()
for p in files:
    if "manuscript_blocks" in p.parts:
        continue
    suffix = p.suffix
    if suffix == ".py":
        compile(p.read_text(), str(p.relative_to(ROOT)), "exec")
        counts["named Python source compiled"] += 1
    elif suffix == ".sh":
        subprocess.run(["bash", "-n", str(p)], check=True)
        counts["named shell scripts parsed"] += 1
    elif suffix in {".yaml", ".yml"}:
        yaml.load(p.read_text(), Loader=UniqueLoader)
        counts["named YAML files parsed"] += 1
    elif suffix == ".json" or p.name.endswith(".json.example"):
        json.loads(p.read_text())
        counts["named JSON files parsed"] += 1

# Check actual Compose merged definitions syntactically, not Docker semantics.
for p in ROOT.glob("compose*.yaml"):
    data = yaml.load(p.read_text(), Loader=UniqueLoader)
    assert isinstance(data.get("services"), dict), p

# A bounded classification of full Python snippets and JSON objects.
# Instructions, language fragments and dependent command/config snippets are not executable alone.
rows=[]
for p in archive:
    code = p.read_text().strip("\n")
    kind = "fragment / command / SQL / config; see named artifacts"
    status = "not standalone-executed"
    if re.match(r"^(?:from [\w.]+ import |import [\w]|def [\w]+\(|class [\w]+[:(])", code):
        try:
            ast.parse(code, filename=p.name)
            kind, status = "Python", "AST parsed (not run)"
            counts["archived Python-start snippets parsed"] += 1
        except SyntaxError as exc:
            kind, status = "Python fragment", f"parse blocked: {exc.msg} at {exc.lineno}"
            counts["archived Python parse blockers"] += 1
    elif code.startswith("{") and not code.startswith("{{"):
        try:
            json.loads(code)
            kind, status = "JSON", "decoded"
            counts["archived JSON blocks decoded"] += 1
        except json.JSONDecodeError:
            kind, status = "JSON fragment / other", "not standalone"
    elif code.startswith(("#!/usr/bin/env bash","set -a\n","mkdir -p ","docker compose ","curl -","jq ","source ","export ","dc ","dc_all(","run_spark ","airflow ","python -","python3.11 -","pip install ","set -o pipefail","for artifact in ")):
        result = subprocess.run(["bash","-n"],input=code,text=True,capture_output=True)
        if result.returncode == 0:
            kind, status = "shell", "bash -n passed (not executed)"
            counts["archived shell blocks parsed"] += 1
        else:
            kind, status = "shell fragment", result.stderr.strip().replace("\n","; ")
            counts["archived shell parse blockers"] += 1
    rows.append((p.name,kind,status))
with (ROOT/"SNIPPET_STATUS.tsv").open("w") as f:
    f.write("snippet\tclassification\tobserved_check\n")
    for row in rows:
        f.write("\t".join(row)+"\n")
counts["archived blocks indexed"] = len(archive)

# Resolve dbt refs and sources against the actual project files.
dbt = ROOT / "transformations/dbt"
models = {p.stem for p in (dbt/"models").rglob("*.sql")}
source_yaml = yaml.safe_load((dbt/"models/sources.yml").read_text())
sources = {(x["name"],y["name"]) for x in source_yaml["sources"] for y in x["tables"]}
for p in dbt.rglob("*.sql"):
    text = p.read_text()
    for ref in re.findall(r"\bref\(\s*['\"]([^'\"]+)['\"]\s*\)",text):
        assert ref in models, (p, ref)
        counts["dbt refs resolved"] += 1
    for ref in re.findall(r"\bsource\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\)",text):
        assert ref in sources,(p,ref)
        counts["dbt sources resolved"] += 1
print(json.dumps(dict(counts),indent=2))
print("Static verification passed; no claim of SQL engine compilation or live integration.")
