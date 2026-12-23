"""Rebuild chapter 24–29 figures from gateway_lab.py command outputs."""
import ast
import re
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
ink, muted, blue, teal, brown = "#142b45", "#485f76", "#2255b7", "#087365", "#a84309"


def rows(topic):
    return (root / "outputs" / f"gateway-{topic}.txt").read_text().splitlines()


def grid(topic, title, subtitle, headers, data):
    height = 147 + 64 * len(data)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {height}" '
           'font-family="system-ui, PingFang SC, sans-serif">',
           '<rect width="100%" height="100%" rx="14" fill="#f8fafc"/>']

    def label(x, y, text, size=18, color=ink, weight=500, align="middle"):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{align}">{escape(str(text))}</text>')

    label(24, 38, title, 23, ink, 700, "start")
    label(24, 69, subtitle, 16, muted, 400, "start")
    w = 724 / len(headers)
    for j, heading in enumerate(headers):
        label(18 + (j + .5) * w, 111, heading, 17, muted)
    for i, row in enumerate(data):
        for j, (value, category) in enumerate(row):
            x, y = 18 + j * w, 131 + 64 * i
            color, fill = [(blue, "#e3edff"), (teal, "#dbf4ed"), (brown, "#ffeedb"),
                           (muted, "#e9edf3")][category]
            out.append(f'<rect x="{x+4}" y="{y}" width="{w-8}" height="53" rx="9" fill="{fill}"/>')
            label(x + w / 2, y + 33, value, 17, color, 600)
    (root / "figures" / f"gateway-{topic}.svg").write_text("\n".join(out) + "\n</svg>\n")


for topic, title, names in [
    ("routes", "同一路径下，模型名决定后续调用", ["draft", "absent"]),
    ("request", "请求还没离开网关，上游会看到什么？", ["正常", "明确拒绝", "审核故障"]),
    ("webhook", "上游都返回了摘要，客户端却有三种结果", ["原样放行", "拒绝交付", "替换草稿"]),
]:
    result = []
    for name, line in zip(names, rows(topic)):
        _, status, hits, calls, body = line.split(" ｜")
        sent = int(hits.split()[1])
        ok = "200" in status
        result.append([(name, 0), ("请求审核" if "messages" in calls else "未回调", 0 if "messages" in calls else 3),
                       (f"{sent} 次", 1 if sent else 3),
                       ("响应审核" if "choices" in calls else "未回调", 0 if "choices" in calls else 3),
                       (status, 1 if ok else 2)])
    grid(topic, title, "每一行是一次真实网关请求。灰色表示未调用，橙色表示客户端收到错误。",
         ["输入或策略", "请求侧", "上游", "响应侧", "客户端"], result)

stream = rows("stream")
sizes = ast.literal_eval(stream[0].split("字节 ")[1])
sent = re.findall(r"[甲乙] (\d+)", stream[1])
grid("stream", "送审窗口包含重叠，客户端只收原始帧", "两个窗口属于同一次请求。第二个窗口被拒绝，已交付的甲仍留在客户端。",
     ["窗口", "审核服务收到", "网关决定", "客户端新增正文"],
     [[("首窗", 0), (f"{sizes[0]} 字节", 0), ("放行", 1), (sent[0]+" 个甲", 1)],
      [("尾窗", 0), (f"{sizes[1]} 字节", 0), ("中断", 2), (sent[1]+" 个乙", 2)]])
steps = rows("correlation")[1].split(" ", 1)[1].split(" → ")
names = ast.literal_eval(rows("correlation")[0].split(" ｜")[0][3:])
grid("correlation", "第二个请求先收到回答", "横向依次读四个回调。蓝色写入上下文，绿色取出对应上下文。",
     ["任务", "先到", "接着", "先返回", "后返回"],
     [[(name, 0)] + [(key, 0 if event.endswith("request") else 1) if event.startswith(key+"/")
                     else ("—", 3) for event in steps] for key, name in zip(["one", "two"], names)])
mcp = rows("mcp")
direct = ast.literal_eval(mcp[0].split("本地收据 ")[1])[0]
data = [[("直连测试函数", 3), (direct, 0), ("未经过网关", 3), (direct, 1)]]
for line in mcp[2:]:
    name = line.split()[1]
    rejected = "拒绝 True" in line
    data.append([("MCP 路由", 0), (name, 0), ("拒绝" if rejected else "放行", 2 if rejected else 1),
                 ("无" if rejected else name, 3 if rejected else 1)])
grid("mcp", "沿着调用找工具端的收据", "所有工具只写临时文件。最右列只统计这次调用新增的收据。",
     ["路径", "工具名", "网关决定", "新增收据"], data)
