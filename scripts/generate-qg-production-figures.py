"""Render the last three chapters from recorded local runs. No model needed."""
import json
from pathlib import Path
from html import escape

root = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
source = root / "outputs"
dest = root / "figures"
dest.mkdir(exist_ok=True)


def draw(slug, title, subtitle, headings, rows, xs):
    h = 154 + 60 * len(rows)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" role="img" aria-labelledby="t d">',
           f'<title id="t">{escape(title)}</title><desc id="d">{escape(subtitle)}</desc>',
           f'<rect width="900" height="{h}" fill="#f5f8fc" rx="16"/>',
           '<g font-family="system-ui, PingFang SC, sans-serif" fill="#16344b">',
           f'<text x="32" y="40" font-weight="650" font-size="24">{escape(title)}</text>',
           f'<text x="32" y="75" font-size="17">{escape(subtitle)}</text>']
    for x, heading in zip(xs, headings):
        svg.append(f'<text x="{x}" y="115" font-size="16" fill="#425b75">{heading}</text>')
    for i, (kind, *row) in enumerate(rows):
        y = 132 + 60 * i
        ink, fill = {"ok": ("#096451", "#dfefea"), "hold": ("#8d4117", "#fceddc"),
                     "neutral": ("#1d4f8a", "#e0ecfb")}[kind]
        svg.append(f'<rect x="19" y="{y}" width="862" height="50" rx="9" fill="{fill}"/>')
        for x, value in zip(xs, row):
            svg.append(f'<text x="{x}" y="{y+32}" font-weight="550" fill="{ink}" font-size="19">{escape(str(value))}</text>')
    svg.append("</g></svg>")
    (dest / f"{slug}.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


policy = (source / "policy-integration.txt").read_text().splitlines()
rows = []
for line in policy[1:10]:
    name, labels, action, _, code, _, hits = line.split()
    rows.append(("ok" if action == "allow" else "neutral" if action == "review" else "hold",
                 name, labels, action, code, hits))
draw("policy-integration", "同一个判级，交付条件各不相同", "本地 Gen-0.6B 负责判级，审核服务结合租户、审批和任务状态决定下一步。",
     ["用例", "请求 / 回答", "策略决定", "客户端 HTTP", "上游次数"], rows, [36, 164, 400, 586, 760])

agent = (source / "third-party-agent.txt").read_text().splitlines()
rows = []
for line in agent:
    if line.startswith("建议"):
        _, name, _, checked, _, call, _, receipt, draft = line.split()
        rows.append(("ok" if name == "save_draft" or receipt == "[]" else "hold",
                     name, "开启" if checked == "True" else "关闭", receipt.strip("[]'") or "无", draft))
assert len(rows) == 3
draw("third-party-agent", "相同的最终回复，三种执行结果", "OpenAI Agents SDK 调用了本地函数。收据只记录本次模拟动作。",
     ["工具建议", "宿主检查", "本地收据", "客户端看到的回复"], rows, [36, 245, 412, 608])

report = json.loads((source / "operations.json").read_text())
rows = []
for stage, r in zip(["基线", "更改策略", "恢复策略", "切换模型", "恢复模型"], [report["warmup"], *report["rollback"]]):
    pending = sum(x["decision"] == "review" for x in r["rows"])
    rows.append(("hold" if pending else "ok", stage, r["policy"], "4 位" if r["bits"] else "BF16",
                 r["reviews"], r["passed"], pending))
draw("operations", "五条工单回放里，哪些请求走到了响应审核", "每次只换一项。请求被扣住时，响应审核次数也随之下降。",
     ["操作", "策略", "模型精度", "审核次数", "交付", "待复核"], rows, [36, 216, 349, 513, 670, 781])

routes = json.loads((source / "production-routes.json").read_text())["runs"]
host = json.loads((source / "production-host.json").read_text())["runs"]
rows = []
for sample in ("正常", "撤回", "保留"):
    selected = [r for r in routes + host if r["case"] == sample]
    assert [r["group"] for r in selected] == ["proxy", "mcp", "host"]
    labels = {"scope_denied":"宿主拒绝", "mcp_denied":"MCP 拒绝", "step_hold":"Step 待复核"}
    def display(row):
        if row["receipts"]:
            return {"save_draft":"保存草稿","send_mail":"模拟外发"}[row["receipts"][0]["name"]]
        return labels[row["outcome"]]
    rows.append(("hold" if sample=="保留" else "ok", sample, *map(display, selected)))
draw("production-matrix", "同一任务进入三种接入范围", "逐行比较终端收据和拒绝位置。模拟外发只在本机 SQLite 写一行。",
     ["测试条件","代理模型","增加 MCP","增加宿主事件"], rows, [36,217,433,642])
