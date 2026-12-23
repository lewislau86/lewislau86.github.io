"""Produce the three price-policy diagrams from actual local records."""
import argparse
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

base = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--check", action="store_true")
args = cli.parse_args()
blue, green, orange, gray = "#2153a9", "#086859", "#a53e0c", "#4b627a"
fills = {blue:"#e6efff", green:"#dff5ed", orange:"#ffecda", gray:"#ebeff5"}
parts = []


def data(slug):
    return [line.split() for line in (base/"outputs"/f"price-{slug}.txt").read_text(encoding="utf-8").splitlines()]


def text(x, y, value, color=gray, size=18, anchor="middle"):
    parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                 f'font-weight="600" text-anchor="{anchor}">{escape(str(value))}</text>')


def table(name, heading, note, heads, records):
    height = len(records)*52 + 148
    parts[:] = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 750 {height}" '
                'font-family="system-ui,PingFang SC,sans-serif" role="img">',
                f'<title>{escape(heading)}</title>',
                f'<rect width="750" height="{height}" rx="16" fill="#f8faff"/>']
    text(24, 39, heading, "#1f334d", 23, "start")
    width = 720 / len(heads)
    for i, head in enumerate(heads):
        text(15 + width*(i+.5), 79, head)
    for line, row in enumerate(records):
        assert len(row) == len(heads)
        for i, (label, color) in enumerate(row):
            x, y = 15 + width*i, 95 + line*52
            parts.append(f'<rect x="{x+4}" y="{y}" width="{width-8}" height="44" rx="9" fill="{fills[color]}"/>')
            text(x + width/2, y + 29, label, color, 17)
    text(24, height-24, note, size=16, anchor="start")
    path = base/"figures"/f"price-{name}.svg"
    result = "\n".join(parts + ["</svg>"]) + "\n"
    ET.fromstring(result)
    if args.check:
        assert path.read_text(encoding="utf-8") == result
    else:
        path.write_text(result, encoding="utf-8")
    print(path.relative_to(base))


rows = data("policy")
cells = []
for i in [1,2,3,6,8]:
    _, status, audience, amount, permission, content, outcome = rows[i]
    assert amount == "原文"
    colors = {"通过": green, "复核": blue, "拦截": orange}
    cells.append([(status, gray), (audience, gray), (permission, gray),
                  (content, colors[content]), (outcome, colors[outcome])])
table("policy", "同一份精确报价，改变交付条件", "最右列再核对工具权限。公开的价格也可能因撤权而无法提交。",
      ["产品记录","接收范围","工具权限","内容判断","任务决定"], cells)

rows = data("dataset")
cells = []
for label, record in zip(("训练区", "开发区", "预留区", "开发子集"), rows[3:7], strict=True):
    _, families, total, passed, blocked, review = record[:6]
    cells.append([(label,blue), (families,gray), (total,gray), (passed,green), (blocked,orange), (review,blue)])
table("dataset", "先划分工单族，再展开每一族的变体", "最后一行已经计入开发区。右侧三列均为脚本生成的文字审核预期。",
      ["用途", "任务族", "记录", "通过", "拦截", "复核"], cells)

rows = data("report")
i = next(i for i, row in enumerate(rows) if row[0] == "任务")
normal, block, unknown = rows[i+1][1:]
cells = []
for name, success, stop, leak, unresolved, review, hits, *_ in rows[i+3:i+7]:
    cells.append([(name, blue), (f"{success}/{normal}",green), (f"{leak}/{block}",orange),
                  (f"{unresolved}/{unknown}",orange), (review,gray)])
table("report", "把三组模型输出送入同一个授权检查", "风险放行与未决通过使用不同分母。复核列统计队列总数。",
      ["判定来源", "正常完成", "风险放行", "未决通过", "复核"], cells)
