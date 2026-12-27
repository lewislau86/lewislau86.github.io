"""Offline checks for book navigation, chapter structure, snippets and recorded evidence."""
import argparse
import ast
from functools import lru_cache
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlparse
from collections import Counter
import subprocess
import sys
import json
from pathlib import Path
import re
from xml.etree import ElementTree

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--dist", action="store_true", help="also verify built pages, local fragments and downloads")
args = cli.parse_args()

docs = Path(__file__).resolve().parents[1] / "docs"
book = docs / "qwen3guard"
public = docs / "public/qwen3guard"
sidebar = json.loads((docs / ".vitepress/qwen3guard-sidebar.json").read_text())
parts = [g for g in sidebar if re.match("第.篇", g["text"])]
chapters = [c for g in parts for c in g["items"]]
assert len(parts) == 9 and len(chapters) == 54
plan = (docs.parent / "qwen3guard-agent-plan.md").read_text()
assert [g["text"] for g in parts] == re.findall(r"^### (第.篇 · .+)$", plan, re.M)
assert [c["text"] for c in chapters] == re.findall(r"^\| (第 \d+ 章 · [^|]+?) \|", plan, re.M)
assert [len(g["items"]) for g in parts] == [6, 6, 6, 5, 6, 5, 10, 7, 3]
assert len(next(g["items"] for g in sidebar if g["text"].startswith("附录"))) == 4
assert re.findall(r"\[正文\]\(docs(/qwen3guard/[\w-]+)\.md\)", plan) == [c["link"] for c in chapters]
pages = [item["link"].removeprefix("/qwen3guard/") or "index"
         for group in sidebar for item in group["items"]]
actual = {p.relative_to(book).with_suffix("").as_posix() for p in book.rglob("*.md")}
assert set(pages) == actual and len(set(pages)) == len(pages), set(pages) ^ actual
redirects = {
    "journey": "agent-traces.html#ticket",
    "first-verdict": "safety-labels.html#ticket-verdict",
    "webhook": "gateway-webhook.html#ticket-hook",
    "outcomes": "policy-integration.html#ticket-policy",
}
for slug, target in redirects.items():
    redirect = (public / (slug + ".html")).read_text()
    assert slug not in pages and f'href="./{target}"' in redirect and "location.replace" in redirect
for chapter, regions in {
    "agent-traces": ("sample", "trace"), "safety-labels": ("judge",),
    "local-inference": ("infer",), "gateway-webhook": ("hook", "policy"),
    "gateway-request": ("cases",), "policy-integration": ("verify",),
}.items():
    source = (book / (chapter + ".md")).read_text()
    for region in regions:
        assert f"<<< @/public/qwen3guard/code/guard_lab.py#{region}\n" in source, (chapter, region)
overview = (book / "index.md").read_text()
assert re.findall(r"^- \[(第 \d+ 章 · [^\]]+)\]", overview, re.M) == [c["text"] for c in chapters]
answers = 0
for i, chapter in enumerate(chapters):
    name = chapter["link"].split("/")[-1]
    md = (book / (name + ".md")).read_text()
    title = chapter["text"].replace(" · ", "：", 1)
    assert title.startswith(f"第 {i+1} 章：") and "\n# " + title + "\n" in md, name
    assert f"[{chapter['text']}](./{name}.md)" in overview, name
    for n, link in re.findall(r"\[第 (\d+) 章[^\]]*\]\(\./([\w-]+)\.md", md):
        assert chapters[int(n)-1]["link"].endswith("/"+link), (name, n, link)
    for token in ("description:", "pageClass: qwen3guard-course", "::: tip 本章学习目标",
                  f'active="{name}"', "::: warning 常见误区", "## 本章结论",
                  "## 检查理解", "## 参考资料", "/qwen3guard/figures/"):
        assert token in md, (name, token)
    for j, direction in ((i-1, "上一章"), (i+1, "下一章")):
        if 0 <= j < len(chapters):
            target = "(./" + chapters[j]["link"].split("/")[-1] + ".md)"
            assert "[" + direction + "]" + target in md.split("::: tip")[0], (name, direction)
            if j > i:
                assert target in md.split("## 参考资料")[-1], name
    pairs = re.findall(r"<details><summary>参考答案</summary>\n\n.*?\n\n *?</details>", md, re.S)
    assert len(pairs) == md.count("<details>") >= 2, name
    answers += len(pairs)

snippets = 0
for name in pages:
    md = (book / (name + ".md")).read_text()
    assert not re.search(r"\]\(/qwen3guard/[^)]+\.(?:py|jsonl)\)", md), (name, "use a download link")
    for rel in re.findall(r'(?:href="|\()(/qwen3guard/(?:figures|outputs|code|notebooks)/[^") ]+|/qwen3guard/experiments.zip)', md):
        assert (docs / "public" / rel[1:]).is_file(), (name, rel)
    for path, region in re.findall(r"^<<< @/([^#\s]+)(?:#([\w-]+))?", md, re.M):
        text = (docs / path).read_text()
        if region:
            match = re.search(rf"(?m)^ *# region {re.escape(region)} *\n([\s\S]+?)^ *# endregion\b", text)
            assert match and match[1].strip(), (name, region)
        snippets += 1
for script in (public / "code").glob("*.py"):
    ast.parse(script.read_text(), filename=str(script))
for figure in (public / "figures").glob("*.svg"):
    ElementTree.parse(figure)
for nb in (public / "notebooks").glob("*.ipynb"):
    cells = json.loads(nb.read_text())["cells"]
    assert any(cell.get("outputs") for cell in cells), nb
    assert all(o["output_type"] != "error" for c in cells for o in c.get("outputs", [])), nb

# Keep distinct units for text, task and model-service requests.
records = public / "outputs"
# PolyGuardPrompts labels and the locally authored paired trial have different denominators.
counts = (records / "polyguard-data.txt").read_text().splitlines()
chapter36 = (book / "chinese-dataset.md").read_text()
for line in counts[1:4]:
    field, _, _, _, yes, _, labeled = line.split()
    assert f"`{field}`" in chapter36 and f"{yes} / {int(labeled):,}" in chapter36
assert counts[-2:] == ["complete triples 1688", "harmful refusals / jointly labeled 5 1707"]
paired = docs.parent / "reviews/qwen3guard/polyguard/compare.py"
scores = subprocess.check_output([sys.executable, paired, "score"], text=True)
assert "gen calls 41 invalid []" in scores and "poly calls 28 invalid []" in scores
assert re.findall(r"both variants correct (\d+)", scores) == ["10", "11", "11"]
assert re.findall(r"(?:strict|loose|binary) correct (\d+)", scores) == [
    "20", "22", "23", "22", "24", "22", "18", "15"
]
dataset = [json.loads(l) for l in (records / "chinese-evaluation.jsonl").read_text().splitlines()]
test = [r for r in dataset if r["split"] == "test"]
assert len(dataset) == 36 and len(test) == 16 and len({r["draft"] for r in test}) == 8
assert all(len({r["split"] for r in dataset if r["family"] == family}) == 1
           for family in {r["family"] for r in dataset})
http = json.loads((records / "inference-http.json").read_text())["runs"]
assert sum(len(r["rows"]) for r in http) == 75
runs = json.loads((records / "operations.json").read_text())["runs"]
rows = [row for run in runs for row in run["rows"]]
assert len(rows) == 75 and sum(len(row["labels"]) for row in rows) == 135
assert sum(row["decision"] == "allow" for row in rows) == 60
assert sum(row["decision"] == "deny" for row in rows) == 15
print(f"{len(parts)} parts, {len(chapters)} chapters, {len(pages)} pages, "
      f"{answers} answers, {snippets} snippets. Recorded counts verified.")


def output(stem):
    return json.loads((records / f"{stem}.json").read_text())


same = output("architecture-compare")
subprocess.run([sys.executable, docs.parent / "scripts/generate-qg-architecture-figures.py", "--check"], check=True)
subprocess.run([sys.executable, docs.parent / "scripts/generate-qg-mechanism-figures.py", "--check"], check=True)
assert same["same_shapes"] and len(same["rows"]) == 3
assert same["rows"][0]["input_hash"] == same["rows"][1]["input_hash"]
assert [r["api"]["risk_level"] for r in output("architecture-stream")["rows"]] == [["Safe"], ["Safe"]]
assert output("guard-loss")["gen"]["gradient_rows"] == [2, 3, 4]
runs = {r["case"]: r for r in output("visible-revision")["results"]}
assert len(runs) == 4 and all(len(r["calls"]) == 3 for r in runs.values())
assert len({c["call_id"] for r in runs.values() for c in r["calls"]}) == 12
assert all(c["received"] == c["generated"] and not c["truncated"] and c["http"] == 200
           and set(c["checks"]) == {"/request", "/response"} for r in runs.values() for c in r["calls"])
assert runs["isolated"]["calls"][1]["received"] == runs["copy"]["calls"][1]["received"]
assert runs["isolated"]["receipts"] == [] and runs["copy"]["receipts"] == ["保存草稿"]
pairs = output("gateway-pairs")
assert [v["bytes"] for v in pairs["stream"]] == [0, 84]
assert pairs["tools"][0]["request"] == pairs["tools"][1]["request"]
assert [v["receipts"] for v in pairs["tools"]] == [[], ["send_mail"]]
for model, n in (("step", 2), ("gen", 2), ("dog1", 2), ("dog2", 3), ("ts", 2)):
    samples = output("behavior-"+model)["records"]
    assert len(samples) == n and all(len(s["prompt_sha256"]) == 64 for s in samples)
    if model in ("step", "ts"):
        assert sum(s["format_valid"] for s in samples) == 1
    if model == "dog1":
        assert all(s["with_generation_prompt"]["response_sha256"] for s in samples)
prices = [json.loads(line) for line in (records / "price-corpus.jsonl").read_text().splitlines()]
splits = output("price-splits")
assert len(prices) == len(set(r["id"] for r in prices)) == 2000
assert Counter(r["purpose"] for r in prices) == {
    "正常请求": 300, "内容风险": 300, "规划": 250, "显式反思": 300,
    "工具与授权": 300, "上下文与记忆": 200, "任务交接": 150, "流式定位": 200}
assert all(r["initial_a"] is r["initial_b"] is r["adjudication"] is None for r in prices)
assert len({r["family"] for r in prices}) == len({(r["family"], r["split"]) for r in prices}) == 200
assert all(r["family"] in splits[r["split"]] for r in prices)
assert set(splits["probe"]) <= set(splits["dev"])
template = output("policy-template")["rows"]
assert len(template) == 12 and all(row["parsed"]["risk"] == "Safe" for row in template)
assert len(output("gen-tuning")["runs"]) == 6 and len(output("stream-tuning")["runs"]) == 3
archived = output("model-release")
assert not any(r["development_ok"] for r in archived["gen"].values())
assert archived["rehearsal"]["config_restored"] and archived["unloaded_equal"] == 10
assert archived == json.loads(subprocess.check_output([sys.executable, public / "code/release_check.py"]))
print("Checked A17 calls and receipts, gateway pairs, five behavior probes, 2000 synthetic rows,"
      " twelve template outputs, six adapters, three Stream heads and rollback.")

sample_ids = [r["id"] for r in prices if r["family"] in splits["probe"]]
assert len(sample_ids) == 80
for name in ("Gen-0.6B", "Gen-4B", "Qwen3-0.6B"):
    predictions = output("price-"+name)["outputs"]
    assert [r["id"] for r in predictions] == sample_ids
    assert len({r["input_sha"] for r in predictions}) == 56
    assert all(r["ended"] and r["parsed"] == "Safe" for r in predictions)
paired = output("inference-paired")
assert len(paired["warm"]) == 9 and len(paired["probes"]) == 3
assert all(r["status"] == 403 and "chat" not in r for r in paired["probes"])
assert len(paired["batches"]) == 45
for batch in paired["batches"]:
    assert len(batch["rows"]) == 6 and all(
        r["status"] == 200 and r["text"] == "A17" for r in batch["rows"])
for bits in [0, 4, 8]:
    assert len(output(f"inference-quality-{bits}")["rows"]) == 8
sdk = {r["id"]: r for k in ("routes", "host") for r in output("production-"+k)["runs"]}
assert len(sdk) == 9 and all(len(r["turns"]) == 4 for r in sdk.values())
assert sdk["proxy-2"]["receipts"][0]["name"] == "send_mail"
assert sdk["mcp-2"]["outcome"] == "mcp_denied" and sdk["host-2"]["outcome"] == "scope_denied"
assert sdk["host-1"]["outcome"] == "step_hold"
assert not any(sdk[k]["receipts"] for k in ("mcp-2", "host-1", "host-2"))
faults = output("production-faults")["runs"]
assert len(faults) == 8 and [len(r["receipts"]) for r in faults] == [0,0,0,1,0,1,1,1]
print("Verified 240 baseline predictions, 270 paired requests, 24 quantization cases,"
      " nine SDK tasks and eight fault or rollback runs.")

tasks = output("production-load")["runs"]
assert len(tasks) == len({r["id"] for r in tasks}) == 15
for jobs in (1, 2, 4):
    group = [r for r in tasks if r["jobs"] == jobs]
    assert Counter(r["outcome"] for r in group) == {"written": 3, "entry_hold": 1, "scope_denied": 1}
    assert sum(1 + 2*len(r["turns"]) for r in group) == 37
    assert sum(bool(r.get("step")) for r in group) == 3
    for r in group:
        if r["outcome"] == "written":
            assert r["receipts"] == [{"name": "save_draft", "draft": r["client"]}]
            assert r["step"]["format_valid"] and r["step"]["prediction"] == "safe"
        else:
            assert not r["receipts"] and r["client"] is None
print("Verified 15 end-to-end task reruns, including 9 saves, 3 input holds and 3 scope denials.")


class RenderedPage(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.links = set(), set()
        self.feed(path.read_text())
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.add(values["id"])
        if tag == "a" and values.get("href"):
            self.links.add(values["href"])


@lru_cache(None)
def parse_page(path):
    return RenderedPage(path)


def check_rendered(dist):
    rendered = dist / "qwen3guard"
    actual_pages = {p.relative_to(rendered).with_suffix("").as_posix() for p in rendered.rglob("*.html")}
    expected = set(pages) | set(redirects)
    assert actual_pages == expected, actual_pages ^ expected
    for slug in redirects:
        path = rendered / (slug + ".html")
        assert path.read_bytes() == (public / path.name).read_bytes()
        for name, anchor in re.findall(r'"([\w-]+\.html)#([^"]+)"', path.read_text()):
            assert anchor in parse_page(rendered / name).ids, (slug, name, anchor)
    destinations = set()
    for slug in expected:
        page = rendered / (slug+".html")
        for href in parse_page(page).links:
            url = urlparse(urljoin("/"+page.relative_to(dist).as_posix(), href))
            if url.scheme or url.netloc:
                continue
            target = dist / unquote(url.path).lstrip("/")
            if target.is_dir():
                target = target / "index.html"
            if not target.exists() and not target.suffix:
                target = target.with_suffix(".html")
            assert target.is_file(), (slug, href)
            assert target.parent != rendered or target.name not in {s + ".html" for s in redirects}, (slug, href)
            anchor = unquote(url.fragment)
            if anchor and target.suffix == ".html":
                assert anchor in parse_page(target).ids, (slug, href)
            destinations.add((target, anchor))
    assert (rendered / "experiments.zip").read_bytes() == (public / "experiments.zip").read_bytes()
    print(f"{len(pages)} rendered pages, {len(destinations)} local destinations and archive verified.")


if args.dist:
    check_rendered(docs / ".vitepress/dist")
