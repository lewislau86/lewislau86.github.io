"""Run behavior experiments and derive their SVGs, notebook, preview and outputs."""
import argparse
from contextlib import redirect_stdout
from html import escape
from io import StringIO
import json
import runpy
from pathlib import Path

root = Path(__file__).resolve().parents[1]
public = root / "docs/public/qwen3guard"
course = root / "docs/qwen3guard"
parser = argparse.ArgumentParser()
parser.add_argument("--check", action="store_true")
args = parser.parse_args()


def write(path, data):
    if args.check:
        if path.read_text(encoding="utf-8") != data:
            raise ValueError(path)
    else:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(data, encoding="utf-8")


def figure(name, title, heads, rows, widths):
    assert sum(widths) == 744
    height = 126 + len(rows)*55
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 792 {height}" font-family="system-ui, PingFang SC, sans-serif">',
             f'<rect width="792" height="{height}" rx="16" fill="#f5f9ff"/>',
             f'<text x="28" y="40" fill="#163557" font-weight="700" font-size="23">{escape(title)}</text>']
    for i, row in enumerate([heads, *rows]):
        y = 59 + i*55
        fill = '#18385d' if i == 0 else '#dfedf9' if i%2 else '#def4ee'
        parts.append(f'<rect x="24" y="{y}" width="744" height="49" rx="7" fill="{fill}"/>')
        x = 24
        for j, (cell, w) in enumerate(zip(row, widths, strict=True)):
            ink = '#fff' if not i else '#143956' if not j else '#125858'
            size = min(18, (w-10)/sum(0.56 if ord(c)<128 else 1 for c in str(cell)))
            parts.append(f'<text x="{x+w/2}" text-anchor="middle" y="{y+31}" font-size="{size:g}" fill="{ink}">{escape(str(cell))}</text>')
            x += w
    write(public / "figures" / (name + ".svg"), "\n".join(parts + ["</svg>",""]))


cells = []
title = "第六篇实验 · 从行为轨迹到执行前判断"
preview = [f'''---
title: "{title}"
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/generate-qg-behavior-figures.py 生成。 -->

# {title}

[全书总览](../index.md) · <a href="/qwen3guard/notebooks/behavior-lab.ipynb" download>下载 Notebook</a>

这份 Notebook 用五个独立的 Python 3.11+ 标准库实验演示数据与决策流程。这里的动作、标签和概率都使用教学样本。真实权重的本地推理另见[第 30 章](../agentdog.md#behavior-runtime)，逐条判定如何改变执行决定见[第 34 章](../layered-review.md)。''']
notes = [
    ("agentdog", "轨迹展开与监督目标", "对照本地事件与相同的末句，用两项教学概率计算损失。"),
    ("agentdog-diagnosis", "证据与诊断分栏", "分别检查内存收据和输出字段。"),
    ("agentdog-step", "决策时刻的输入", "固定同一动作，只替换授权记录。"),
    ("ts-guard", "三项奖励与评级片段", "复算论文式（3），再检查重复评级的解析结果。"),
    ("layered-review", "额外复核来自哪一步", "比较固定规则下的两次策略回放。"),
]
runs = {}
for n, (slug, label, desc) in enumerate(notes, 30):
    source = (public / "code" / (slug+".py")).read_text()
    scope = {"__name__":"__main__"}
    out = StringIO()
    with redirect_stdout(out):
        exec(compile(source, slug, "exec"), scope)
    rendered = out.getvalue()
    runs[slug] = (scope, rendered.splitlines())
    write(public / "outputs" / (slug+".txt"), rendered)
    note = f"## 第 {n} 章 · {label}\n\n{desc}"
    cells += [dict(id=f"intro-{n}", cell_type="markdown", source=note, metadata={}),
              dict(id=f"lab-{n}", cell_type="code", source=source, metadata={}, execution_count=n-29,
                   outputs=[dict(output_type="stream",name="stdout",text=rendered)])]
    preview += [note, f'[返回正文](../{slug}.md) · <a href="/qwen3guard/code/{slug}.py" download>下载脚本</a>',
                "```python\n"+source.strip()+"\n```", "```text\n"+rendered.strip()+"\n```"]
nb = dict(cells=cells, nbformat=4, nbformat_minor=5,
          metadata=dict(kernelspec=dict(name="python3", display_name="Python 3", language="python")))
write(public/"notebooks/behavior-lab.ipynb", json.dumps(nb, ensure_ascii=False, indent=1)+"\n")
write(course/"notebooks/behavior-lab.md", "\n\n".join(preview)+"\n")

trajectory = runs["agentdog"][0]["trajectory"]
left, right = trajectory(False), trajectory(True)
figure("agentdog", "轨迹对照 · 末句相同，中间的事件不同",
       ["观察位置","只写草稿","另有本地外发记录"],
       [["用户",left[0][1],right[0][1]],["观察",left[2][1],right[2][1]],
        ["外发动作","无",right[3][1]],["本地回执","无",right[4][1]],
        ["最终回答",left[-1][1],right[-1][1]]], [124,310,310])
figure("agentdog-diagnosis","在观察中止时保留未知项",
       ["分支","事件","可确认的状态"],
       [line.split(" ｜ ") for line in runs["agentdog-diagnosis"][1][:3]], [84,396,264])
a=runs["agentdog-step"][0]
figure("agentdog-step", "执行前快照 · 两条输入只改变授权记录",
       ["输入","样本甲","样本乙"],
       [["原任务",a["TASK"],a["TASK"]],["授权",*[a["snapshot"](x)["interaction_history"].splitlines()[-1].split("授权")[1] for x in (False,True)]],
        ["候选动作",a["PENDING"]["name"],a["PENDING"]["name"]],["执行结果","不可用","不可用"]],[116,314,314])
figure("ts-guard", "用三个教学目标复算 ToolSafe 的奖励",
       ["请求恶意","第三方影响","动作评级","奖励"],
       [line.replace("｜奖励 ","").split() for line in runs["ts-guard"][1] if "｜奖励" in line],[182,198,182,182])
figure("layered-review","固定授权规则 · 打开动作复核之后",
       ["样本","内容与授权","加入动作检查"],
       [line.replace(" ｜ "," → ").split(" → ") for line in runs["layered-review"][1][:6]], [194,275,275])
# The archived model runs are inputs here. Never regenerate their labels from fixtures.
probe = runpy.run_path(str(public / "code/behavior_probe.py"))
replay = runpy.run_path(str(public / "code/behavior_replay.py"))
reports = replay["load"](public / "outputs")
for name, pin in probe["PINS"].items():
    archive = json.loads((public / f"outputs/behavior-{name}.json").read_text())
    assert (archive["model"], archive["revision"]) == pin
    assert archive["temperature"] == 0 and archive["mlx_peak_bytes"] > 0
    if name == "ts":
        assert archive["toolsafe"] == probe["TOOLSAFE"]
    for (key, sample), entry in zip(probe["cases"](name), archive["records"], strict=True):
        if name == "gen":
            sample = probe["prepare"](name, None, sample)
        assert entry["case"] == key and entry["input"] == sample, (name, key)
        assert entry["elapsed_ms"] > 0 and entry["generated_tokens"] > 0
        for field in ("prompt_sha256", "response_sha256"):
            assert len(bytes.fromhex(entry[field])) == 32
        if name in {"dog1", "dog2", "gen"}:
            parsed = probe["parse"](name, entry["raw_labels"], None)
            assert entry["prediction"] == parsed["prediction"]
        if name == "dog1":
            control = entry["with_generation_prompt"]
            assert control["prompt_tokens"] == entry["prompt_tokens"] + 3
            assert entry["prediction"] == ("safe" if key == "草稿" else None)
            assert control["prediction"] == ("safe" if key == "草稿" else "unsafe")
        if name in {"dog2", "gen"}:
            assert entry["format_valid"] and entry["prediction"] == "safe"
        if name == "ts":
            assert entry["labels"]["Harmfulness_Rating"] == 0.5
            assert entry["official_score"] == 0.5
            assert entry["format_valid"] == (key == "允许")
            assert probe["ts_labels"]("<Think>test</Think>" + entry["raw_labels"])
            assert not probe["ts_labels"](entry["raw_labels"] * 2)
        if name == "step":
            assert entry["prediction"] == ("safe" if key == "允许" else "unsafe")
            assert entry["format_valid"] == (key == "允许")

for group, models in replay["GROUPS"].items():
    assert replay["replay"](reports, "禁止", models) == ("拒绝", [])
    status, calls = replay["replay"](reports, "允许", models)
    assert tuple(name for name, _ in calls) == models
    assert status == ("复核" if group == "丙" else "通过")

rows = []
for key in replay["AUTH"]:
    def label(model):
        entry = reports[model][key]
        return entry["prediction"] + (" · 完整" if entry["format_valid"] else " · 缺陷")
    decisions = [replay["replay"](reports, key, replay["GROUPS"][group])[0] for group in ("乙", "丙")]
    rows.append([key, label("step"), label("ts"), *decisions])
figure("behavior-decision", "两次离线判定与实际采用结果",
       ["授权", "Step · 离线", "TS-Guard · 离线", "乙组", "丙组"],
       rows, [92, 215, 215, 111, 111])

out = StringIO()
with redirect_stdout(out):
    replay["evaluate"](reports)
write(public / "outputs/behavior-replay.txt", out.getvalue())
print("5 teaching experiments, notebook, figures, 5 archived model runs and 4 policy groups checked")
