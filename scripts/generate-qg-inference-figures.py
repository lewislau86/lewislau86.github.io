"""Plot archived measurements. This script never loads a model or starts a service."""
from html import escape
from pathlib import Path
from statistics import median
import json

BASE = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
OUT = BASE / "figures"
OUT.mkdir(exist_ok=True)
read = lambda key: json.loads((BASE / "outputs" / f"inference-{key}.json").read_text())
colors = ["#2255b7", "#087365", "#ac4709", "#6842a5"]
ink, gray = "#142b45", "#485f76"
svg = []


def text(x, y, s, color=ink, size=17, weight=500, align="start"):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{align}" fill="{color}">{escape(str(s))}</text>')


def box(x, y, w, h, fill="#edf2fa"):
    svg.append(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="6" fill="{fill}"/>')


def begin(title, note):
    svg.clear()
    text(24, 37, title, size=23, weight=700)
    text(24, 69, note, gray, 16)


def finish(name, height):
    body = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {height}" font-family="system-ui, PingFang SC, sans-serif">\n'
    body += '<rect width="100%" height="100%" fill="#f9fbff" rx="14"/>\n'
    (OUT / f"{name}.svg").write_text(body + "\n".join(svg) + "\n</svg>\n")


def bars(rows):
    maximum = max(val for _, val in rows)
    for i,(name,val) in enumerate(rows):
        y = 94 + i*54
        text(25,y+21,name)
        box(198,y,407,30)
        box(198,y,max(1,val/maximum*407),30,colors[i%4])
        text(730,y+21,f"{val:,.2f}",ink,17,600,"end")


cpu, mps, bf, q8, q4 = [read(key) for key in ("cpu", "mps", "mlx", "mlx8", "mlx4")]
assert all([r["digest"] for r in d["samples"]] == [r["digest"] for r in cpu["samples"]]
           for d in [mps,bf,q8,q4])
assert all([r["generated"] for r in d["samples"]] == [r["generated"] for r in cpu["samples"]]
           for d in [mps,bf,q8])
begin("同一条草稿请求，时间花在哪里？", "CPU FP32 · 五条样本跑完后，重复草稿请求。各阶段分别取中位数，单位为毫秒。")
bars([(name,median(r["ms"][i] for r in cpu["repeat"])) for i,name in enumerate(
    ["模板与分词","预填充与首次选择","逐步解码至结束","解码文本与解析"])])
finish("local-inference",318)
begin("同一份权重，切换执行后端", "M4 · 草稿请求三次重复的分段总时间中位数，单位为毫秒。")
bars([(name,median(sum(r["ms"]) for r in d["repeat"])) for name,d in
      [("CPU · FP32",cpu), ("MPS · BF16",mps), ("MLX · BF16",bf)]])
finish("apple-silicon",264)
begin("量化降低了多少活跃内存？", "MLX · 加载或量化完成并同步后、第一次请求前，单位为 MiB。")
bars([(name,d["allocated_bytes"] / 2**20) for name,d in [("BF16",bf),("8 位",q8),("4 位",q4)]])
finish("quantization",264)
cache = cpu["cache"]
begin("两条不同的回答，可以共用多少前缀？", "CPU FP32 · 绿色是相同的输入编号，蓝色部分需要分别计算。")
for i,(name,width) in enumerate(zip(("否决","采纳"),cache["widths"])):
    split = cache["prefix"]
    scale = 526 / max(cache["widths"])
    y = 95 + 65*i
    text(25,y+27,name)
    for x,w,c in [(100,split,colors[1]),(100+split*scale,width-split,colors[0])]:
        box(x,y,scale*w,42,c)
        text(x+w*scale/2,y+27,str(w),"#fff",18,600,"middle")
    text(735,y+27,f"{width} 个",ink,16,500,"end")
text(25,250,"这张图按 Token 数绘制，条形长度不代表实测耗时。",gray,16)
finish("prefix-cache",277)
plans = [r["width"] for r in cpu["samples"]]
begin("同一批请求交给服务，先检查输入宽度", "本地 CPU 参考值，单位为输入 Token。服务器需要分别核验模板和输出。")
bars([(r["name"], r["width"]) for r in cpu["samples"]])
finish("vllm",370)
begin("同一份历史，复用范围取决于请求顺序", "用本地分词结果说明前缀共享的候选范围。SGLang 实际命中还受配置和驱逐影响。")
box(32,153,246,72,"#d6f2eb")
text(155,196,f'公共前缀 · {cache["prefix"]} 个',colors[1],19,650,"middle")
svg.append('<path d="M278 189H368V128H465M368 189V250H465" stroke="#71849b" stroke-width="2.5" fill="none"/>')
for i,(name,length) in enumerate(zip(("否决","采纳"),cache["widths"])):
    y=92+i*122
    box(465,y,262,72,"#dce8ff")
    text(596,y+43,f'{name}后缀 · {length-cache["prefix"]} 个',colors[0],19,650,"middle")
finish("sglang",310)
runs=read("http")["runs"]
begin("客户端增多时，尾部请求等了多久？", "MLX-LM 本地 HTTP，每档使用相同的请求集合。所有时间均为客户端毫秒数。")
for x,h in zip([32,161,298,412,522,620],["并发上限","成功 / 总计","P50","P95","P99","成功请求 / 秒"]):
    text(x,118,h,gray,16)
for i,r in enumerate(runs):
    y=136+i*57
    box(22,y,716,46,["#e4edff","#d6f2eb","#fff0df"][i])
    cells=[r["jobs"],f'{r["success"]} / {r["count"]}',*[f'{r["percentile_ms"][p]:.1f}' for p in ("50","95","99")],r["rps"]]
    for x,cell in zip([48,169,290,398,509,638],cells):
        text(x,y+30,cell,ink,18,600)
finish("load-test",321)

# Fixed arrivals, one round. These are observations, not projected steady-state latencies.
paired = read("paired")
assert sum(len(b["rows"]) for b in paired["batches"]) == 270
assert all(p["status"] == 403 and "chat" not in p for p in paired["probes"])
sample, = [b["rows"] for b in paired["batches"] if b["mode"] == "review"
           and b["case"] == "r4" and b["round"] == 2]
begin("同样的短工单，为什么第四次要等得更久？",
      "每秒计划到达 4 条 · 审核开启 · 第三轮。蓝色为总等待，其中橙色为审核服务入口排队。")
budget = paired["limits"]["p95_ms"]
scale = 492 / max(max(r["wait_ms"] for r in sample), budget)
for i,r in enumerate(sample):
    y = 111 + 48*i
    text(25,y+20,f'{i+1} · {r["tokens"]} 词元',gray,15)
    box(144,y,r["wait_ms"]*scale,30,colors[0])
    if r["guard"]["queue_ms"]*scale >= 1:
        box(144,y,r["guard"]["queue_ms"]*scale,30,colors[2])
    text(730,y+20,f'{r["wait_ms"]:,.0f} ms',ink,16,600,"end")
x = 144 + budget*scale
svg.append(f'<path d="M{x:.1f} 104V393" fill="none" stroke="#1d2331" stroke-width="2" stroke-dasharray="4 4"/>')
text(x,97,f'{budget:,} ms 预算',ink,14,600,"middle")
text(25,421,"左列为序号与聊天输入长度。橙色只表示用时占比，实际入队发生在客户端发出请求之后。",gray,15)
finish("inference-paired",443)
