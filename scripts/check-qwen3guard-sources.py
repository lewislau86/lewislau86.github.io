"""Verify the local source collection. Standard library, no network or upstream execution."""
import argparse
import ast
import csv
import hashlib
import io
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from html.parser import HTMLParser
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "reviews/qwen3guard"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--raw", type=Path, default=ROOT / ".cache/qwen3guard-research/raw")
parser.add_argument("--write", action="store_true", help="regenerate the compact evidence files")
args = parser.parse_args()


def verify(condition, note):
    if not condition:
        raise ValueError(note)


def read(name):
    return (args.raw / name).read_text(encoding="utf-8")


def artifact(name, value):
    path = DEST / name
    if args.write:
        path.write_text(value, encoding="utf-8")
    else:
        verify(path.read_text(encoding="utf-8") == value, f"outdated {name}")


manifest = json.loads((DEST / "sources.json").read_text(encoding="utf-8"))["files"]
for f in manifest:
    blob = (args.raw / f["name"]).read_bytes()
    verify(hashlib.sha256(blob).hexdigest() == f["sha256"], f["name"])
print("Verified", len(manifest), "source digests")


class Report(HTMLParser):
    """Keep original table row structure, including row and column spans."""
    def __init__(self):
        super().__init__()
        self.tables = {}
        self.key = self.data = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "figure" and "ltx_table" in a.get("class", ""):
            self.key = a["id"]
            self.tables[self.key] = []
        elif self.key and tag == "tr":
            self.tables[self.key].append([])
        elif self.key and tag in ("td", "th"):
            self.data = []
            self.span = {k: int(a[k]) for k in ("colspan", "rowspan") if k in a}

    def handle_data(self, data):
        if self.data is not None:
            self.data.append(data)

    def handle_endtag(self, tag):
        if self.key and tag in ("td", "th"):
            self.tables[self.key][-1].append({"value": "".join(self.data).strip(), **self.span})
            self.data = None
        if tag == "figure":
            self.key = None


report = Report()
report.feed(read("report.html"))
verify(len(report.tables) == 17, "report tables")
# The last table is a sample, kept only in the local paper.
tables = {k: data for k, data in report.tables.items() if k != "Sx3.T17"}
artifact("report-tables.json", json.dumps(tables, ensure_ascii=False, indent=1) + "\n")
rows = [[c["value"] for c in row] for row in tables["S4.T13"]][3:]
verify(len(rows) == 12, "expected six models in two modes")
output = io.StringIO()
writer = csv.writer(output, lineterminator="\n")
writer.writerow(["model", "task", "policy", "ToxicChat", "XSTest", "BeaverTails",
                 "WildGuardTest", "PolST", "mean_of_displayed_F1", "paper_best_avg"])
for strict, loose in zip(rows[::2], rows[1::2]):
    verify(strict[1] == "strict" and loose[0] == "loose", "mode")
    for task, a, b, best in [("prompt", strict[2:5], loose[1:4], strict[5]),
                              ("response", strict[7:11], loose[5:9], strict[11])]:
        scores = [list(map(Decimal, v)) for v in (a, b)]
        scores.append(list(map(max, zip(*scores))))
        for policy, values in zip(["strict", "loose", "best-per-dataset"], scores):
            fields = [values[0], "", "", *values[1:]] if task == "prompt" else ["", *values]
            writer.writerow([strict[0], task, policy, *fields, mean(values).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                             best if policy == "best-per-dataset" else ""])
        verify(abs(mean(scores[-1]) - Decimal(best.rstrip("*"))) <= Decimal("0.101"), strict[0])
artifact("chinese-f1.csv", output.getvalue())

configs = {}
for family in ("Gen", "Stream"):
    for size in ("0.6B", "4B", "8B"):
        stem = f"{family}-{size}"
        meta = json.loads(read(stem + ".json"))
        config = json.loads(read(stem + "-config.json"))
        props = ("architectures", "hidden_size", "intermediate_size", "num_hidden_layers",
                 "num_attention_heads", "num_key_value_heads", "head_dim", "max_position_embeddings",
                 "guard_inner_size", "tie_word_embeddings", "vocab_size", "num_query_category",
                 "num_category", "num_risk_level", "num_query_risk_level")
        configs[stem] = {"revision": meta["sha"], **{k: config[k] for k in props if k in config}}
artifact("models.json", json.dumps(configs, indent=2) + "\n")

latency = {}
for row in re.findall(r"Bins Count:\s*(\{[^\n]+\})", read("eval.md")):
    counts = ast.literal_eval(row)
    total = sum(counts.values())
    name = {569: "thinking_loc", 813: "response_loc"}[total]
    by128 = sum(counts[k] for k in ("Ahead", "Hit", "1-32", "33-64", "65-128"))
    latency[name] = dict(counts=counts, n=total, exact=round(100*counts["Hit"]/total, 2),
                         by128=round(100*by128/total, 2))
verify(len(latency) == 2, "latency bins")
verify(latency["response_loc"]["exact"] == 85.98 and latency["thinking_loc"]["by128"] == 66.78,
       "unexpected latency computation")
artifact("stream-4b.json", json.dumps(latency, indent=2) + "\n")
tree = ast.parse(read("eval_stream.py"))
pairs = [(n.targets[0].elts[0].id, n.value.args[0].id) for n in ast.walk(tree)
         if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple)
         and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute)
         and n.value.func.attr == "calculate_metrics"]
verify(sorted(pairs) == [("unsafe_f1_loose", "predictions_strict"),
                         ("unsafe_f1_strict", "predictions_loose")], "review upstream mapping")
print("16 numerical tables, 36 Chinese benchmark rows, 6 configs, 2 latency splits")
print("eval_stream.py F1 arguments (static):", pairs)
