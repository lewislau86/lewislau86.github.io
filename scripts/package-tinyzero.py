"""执行全书实验，从项目源码生成独立脚本、Notebook、静态预览、模型和学习包。"""

import argparse
import contextlib
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/tinyzero"
PUBLIC = ROOT / "docs/public/tinyzero"
sys.dont_write_bytecode = True
sys.path.insert(0, str(PUBLIC))
from tinyzero import Board
from tinyzero.match import PUZZLE, RACE
from tinyzero.network import initialize

# 按依赖顺序嵌入本书自己的库。单文件和 Notebook 都不联网、不依赖已安装的 tinyzero。
MODULES = {
    "setup": "",
    "board": "board match",
    "players": "board match players",
    "rollout": "board match search",
    "mcts": "board match search",
    "encoding": "board match network",
    "two-heads": "board match network",
    "puct": "board match search network",
    "self-play": "board search network training",
    "training": "board match search network training",
    "diagnosis": "board match players search network training arena",
    "arena": "board players search network training arena",
    "export": "board match search network training portable",
    "credit-assignment": "board players search network training arena metrics review",
    "policy-value": "board players search network training arena metrics review",
    "policy-gradient": "board players search network training arena metrics review",
    "advantage": "metrics",
    "learning-signals": "board players search network training arena metrics review",
    "reward-shaping": "board metrics",
    "exploration": "board players search network training arena metrics review tactics",
    "policy-iteration": "board players search network training arena metrics review practice",
    "search-distillation": "board players search network training arena metrics review tactics practice",
    "compute-budget": "board players search network training arena metrics tactics practice",
    "online-learning": "board players search network training arena metrics practice",
    "curriculum": "board players search network training arena metrics tactics practice",
    "continual-learning": "board players search network training arena metrics tactics practice",
    "inductive-bias": "board players search network training arena metrics tactics practice",
    "human-games": "board players search network training arena human_data",
    "beyond-imitation": "board players search network training arena metrics human_data tactics practice contest imitation",
    "two-agents": "board players search network training arena metrics human_data practice contest imitation",
    "playing-style": "board players search network training arena metrics tactics practice contest",
    "league": "board players search network training arena metrics practice contest",
    "browser-training": "board players search network training arena metrics portable local",
    "training-lab": "board players search network training arena metrics portable local",
    "post-training": "board players search network training arena metrics review",
}


def dumps(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def cells_for(slug):
    for module in MODULES[slug].split():
        source = (PUBLIC / "tinyzero" / f"{module}.py").read_text("utf8")
        if module == "match":
            source = "\n".join(line for line in source.splitlines() if line.startswith(("PUZZLE =", "RACE =")))
        else:
            source = re.sub(r"^from \..*\n", "", source, flags=re.M)
        yield f"项目源码 · {module}.py", "", source.strip()
    source = (PUBLIC / "code" / f"{slug}.py").read_text("utf8")
    for i, block in enumerate(re.split(r"^# %% ", source, flags=re.M)[1:], 1):
        name, prompt, code = block.strip().split("\n", 2)
        code = re.sub(r"^from tinyzero.*\n", "", code, flags=re.M).strip()
        yield f"{i}. {name}", prompt.removeprefix("# 导读："), code


def lesson(slug, title, generated):
    url = f"/tinyzero/{slug}"
    repo = f"lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/{slug}.ipynb"
    py = f"standalone/{slug}.py" if slug != "setup" else "code/setup.py"
    cpu = "network" in MODULES[slug]
    requires = "Python 3.10+ 和 PyTorch，CPU 即可" if cpu else "Python 3.10+，只需标准库"
    guide = ("点「打开实验室」编辑并下载副本。运行请用 Colab 或装有 PyTorch 的本地 Jupyter。"
             if cpu else "点「打开实验室」，先运行全部，再修改实验格，按 Shift + Enter 重跑。")
    intro = f"# {title}\n\n[返回正文](https://lewislau86.github.io{url}.html) · {requires}。"
    if slug != "setup":
        intro += "前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。"
    parts = [f'''---
title: "{title}（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文]({url}) · [在 Colab 中运行](https://colab.research.google.com/github/{repo}) · <a href="/tinyzero/notebooks/{slug}.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/{py}" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/{repo})

{guide}
:::''', intro.replace(f"https://lewislau86.github.io{url}.html", url)]
    cells = [dict(cell_type="markdown", id="intro", metadata={}, source=intro)]
    env = {"__name__": "__main__"}
    scripts, outputs = [], []
    for n, (name, prompt, body) in enumerate(cells_for(slug), 1):
        code = re.sub(r"^# (?:end)?region .*\n?", "", body, flags=re.M).strip()
        scripts.append(f"# %% {name}\n# {prompt or '项目源码'}\n{code}")
        heading = "## " + name + ("\n\n" + prompt if prompt else "")
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            exec(compile(code, f"{slug}.py:cell-{n}", "exec"), env)
        text = stream.getvalue()
        outputs.append(text)
        cells.append(dict(cell_type="markdown", id=f"step-{n}", metadata={}, source=heading))
        cells.append(dict(cell_type="code", id=f"code-{n}", execution_count=n, metadata={}, source=code,
                          outputs=[dict(output_type="stream", name="stdout", text=text)] if text else []))
        if prompt:
            parts.append(heading)
        else:
            parts.append(f"::: details {name}")
        parts.extend([f'<p class="nb-label">In [{n}]</p>', f"```python\n{code}\n```"])
        if text:
            parts.append(f"```text\n{text}```")
        if not prompt:
            parts.append(":::")
    if slug == "setup":
        assert env["record"] == PUZZLE
        end = "把第三格的 D4 改成 F5，第五行应为 `XOOOOX...`。再试试 G5。"
        parts.append(end)
        cells.append(dict(cell_type="markdown", id="exercise", metadata={}, source=end))
    else:
        generated[PUBLIC / py] = ("\n\n".join(scripts) + "\n").encode()
    parts.append(f"[返回正文]({url}) · [全书目录](/tinyzero/)")
    meta = dict(kernelspec=dict(display_name="Python 3", language="python", name="python3"))
    generated[PUBLIC / f"notebooks/{slug}.ipynb"] = dumps(dict(nbformat=4, nbformat_minor=5, metadata=meta, cells=cells))
    generated[DOCS / f"notebooks/{slug}.md"] = ("\n\n".join(parts) + "\n").encode()
    chapter = DOCS / f"{slug}.md"
    body = chapter.read_text("utf8")
    if slug == "human-games":
        # 表格按阶段合并了相邻两行输出。逐行核对三列均值及区间。
        pairs = re.findall(r"^(\S+ 自弈[前后]) 猜中 (.+)\n\1 对真人模仿版 (.+)$", "".join(outputs), re.M)
        assert len(pairs) == len(env["routes"]) * 2
        for label, first, second in pairs:
            metrics = re.findall(r"(\d+\.\d+%) \[(\d+\.\d+%), (\d+\.\d+%)\]", first + second)
            assert len(metrics) == 3
            row = label.split() + [f"{avg}（{low}–{high}）" for avg, low, high in metrics]
            if "| " + " | ".join(row) + " |" not in body:
                raise ValueError(f"{slug} 对照表与 Notebook 输出不符：{label}")
    for block in re.findall(r"^```text\n(.*?)^```", body, re.M | re.S):
        if block not in "".join(outputs):
            raise ValueError(f"{slug} 正文与 Notebook 输出不符：{block}")
    return env


def bundle(generated):
    files = [PUBLIC / name for name in ("README.md", "pyproject.toml", "compare.py", "__main__.py", "play.command")]
    for pattern in ("tinyzero/*.py", "tests/test_*.py", "code/*.py", "data/human-games.zip"):
        files.extend(PUBLIC.glob(pattern))
    files.extend(p for p in generated if p.is_relative_to(PUBLIC))
    data = io.BytesIO()
    with ZipFile(data, "w") as archive:
        for path in sorted(files):
            item = ZipInfo("tinyzero/" + path.relative_to(PUBLIC).as_posix())
            item.create_system = 3
            item.external_attr = (0o100755 if path.name == "play.command" else 0o100644) << 16
            archive.writestr(item, generated[path] if path in generated else path.read_bytes(), compress_type=ZIP_DEFLATED)
    return data.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sidebar = json.loads((ROOT / "docs/.vitepress/tinyzero-sidebar.json").read_text("utf8"))
    # 只打包已有正文链接的章节。排除总览、棋盘、Notebook 和无链接的规划条目。
    chapters = [item for group in sidebar[1:] for item in group["items"]
                if re.fullmatch(r"/tinyzero/[^/]+", item.get("link", ""))]
    assert [item["link"].split("/")[-1] for item in chapters] == list(MODULES)
    generated, charts = {}, {}
    models = PUBLIC / "models"
    with tempfile.TemporaryDirectory() as work:
        cwd = Path.cwd()
        try:
            os.chdir(work)
            for item in chapters:
                slug = item["link"].split("/")[-1]
                print(slug, flush=True)
                env = lesson(slug, "TinyZero " + item["text"], generated)
                if "chart" in env:
                    charts[slug] = env["chart"]
                if slug == "training":
                    saved = env["after"]
                if slug == "export":
                    assert env["model"].predict(Board.from_record(PUZZLE)) == saved
                    generated[models / "trained.json"] = env["target"].read_bytes()
                    weights = {k: v.tolist() for k, v in initialize().state_dict().items()}
                    generated[models / "initial.json"] = dumps({"format": "tinyzero-1", "weights": weights})
                if slug == "human-games":
                    generated[models / "tinyzero-human.json"] = env["target"].read_bytes()
                if slug == "arena":
                    generated[models / "history.json"] = dumps({
                        "round_fields": ["records", "pool_size", "last_policy_loss", "last_value_loss"],
                        "training": env["logs"], "evaluation": env["matches"]})
        finally:
            os.chdir(cwd)
    generated[ROOT / "scripts/data/tinyzero-advanced.json"] = dumps(charts)
    generated[PUBLIC / "tinyzero.zip"] = bundle(generated)
    openings = [Board.from_record(r).record().split() for r in (PUZZLE, RACE, "")]
    generated[ROOT / "scripts/data/tinyzero-openings.json"] = (json.dumps(openings) + "\n").encode()
    for path, data in generated.items():
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f"{path} 需要用参考环境重新生成")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    print(f"已核对 {len(chapters)} 章、{len(generated)} 个产物")


if __name__ == "__main__":
    main()
