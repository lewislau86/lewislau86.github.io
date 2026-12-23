"""Generate architecture diagrams and figures from the saved lab observations."""
import re
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "docs/public/qwen3guard"
out = root / "figures"
out.mkdir(exist_ok=True)
ink, muted, blue, teal, orange = "#142b45", "#485f76", "#2255b7", "#087365", "#ac4709"


def read(task):
    return (root / "outputs" / f"{task}.txt").read_text(encoding="utf-8").splitlines()


def box(x, y, w, h, color="#eff4fb", r=10):
    shapes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}" rx="{r}"/>')


def label(x, y, text, color=ink, size=18, weight=500, align="middle"):
    shapes.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                  f'font-weight="{weight}" text-anchor="{align}">{escape(str(text))}</text>')


def start(title, subtitle):
    shapes.clear()
    label(28, 39, title, ink, 23, 700, "start")
    label(28, 68, subtitle, muted, 16, 400, "start")


def finish(name, height):
    header = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {height}" '
              'font-family="system-ui, PingFang SC, sans-serif">\n'
              '<rect width="100%" height="100%" rx="14" fill="#f9fbff"/>\n')
    (out / f"{name}.svg").write_text(header + "\n".join(shapes) + "\n</svg>\n", encoding="utf-8")


shapes = []
start("一份工单，两次放行决定", "从上到下读。蓝色是请求与回答，绿色是网关发起的审核。")
centers = [92, 286, 476, 668]
for x, title in zip(centers, ["客户端", "Agentgateway", "审核服务", "模拟上游"]):
    box(x - 79, 90, 158, 42, "#e0f4ee" if x == 476 else "#e4edff")
    label(x, 117, title, ink, 17, 650)
    shapes.append(f'<path d="M{x} 132V492" stroke="#afbed1" stroke-dasharray="5 5"/>')
for i, (src, dst, text) in enumerate([
    (0, 1, "原始工单"), (1, 2, "审核请求"), (2, 1, "允许转发"),
    (1, 3, "转发含邮箱的工单"), (3, 1, "生成候选摘要"),
    (1, 2, "审核回答"), (2, 1, "允许交付"), (1, 0, "交付摘要")]):
    a, b, y = centers[src], centers[dst], 174 + i * 44
    d = 1 if b > a else -1
    color = teal if 2 in (src, dst) else blue
    label((a+b)//2, y-9, text, color, 17)
    shapes.append(f'<path d="M{a} {y}H{b}m{-10*d} -6l{10*d} 6l{-10*d} 6" fill="none" stroke="{color}" stroke-width="2"/>')
finish("journey", 510)

start("同一条工单，模型看到了多少输入？", "横条含聊天模板和对话。右侧只列 Safety，完整输出见正文。")
rows = re.findall(r"\[(.+?)\] 输入 (\d+) tokens\nSafety: (\w+)", "\n".join(read("judge")))
assert len(rows) == 5
for i, (name, count, grade) in enumerate(rows):
    y = 105 + 47*i
    color = orange if grade == "Unsafe" else teal
    label(28, y+8, name, ink, 17, 500, "start")
    width = round(346*int(count)/max(int(r[1]) for r in rows))
    box(210, y-11, width, 24, color, 5)
    label(568, y+8, count, ink, 17, 600, "start")
    label(684, y+8, grade, color, 18, 700)
finish("verdict", 326)

start("网关发起两次独立的 HTTP 调用", "同一个 Webhook 服务，两个路径。沿每一行从左向右读。")
for i, line in enumerate(read("connect-live")[1:3]):
    path, key, action = re.fullmatch(r"(\/\w+) body keys = \['(\w+)'\] → (.*)", line).groups()
    y = 94 + 104*i
    for x, caption, value, color in [(132, "路径", path, blue), (380, "收到的正文", "body."+key, ink),
                                      (628, "返回给网关", action, teal)]:
        box(x-105, y, 210, 82)
        label(x, y+29, caption, muted, 16)
        label(x, y+60, value, color, 18, 650)
    for x in (256, 504):
        label(x, y+50, "→", blue, 25)
finish("webhook", 304)

start("两个 403，分别发生在哪里？", "横向读调用顺序。短横线表示该步骤没有发生，末列是客户端收到的状态。")
for x, title in zip([108, 275, 393, 524, 672], ["实验", "请求审核", "上游", "回答审核", "客户端"]):
    label(x, 109, title, muted, 17)
cases = read("verify-live")[1:]
assert len(cases) == 5
for i, line in enumerate(cases):
    name, events, status, calls, contact = line.split(" | ")
    y = 120 + 47*i
    fields = dict(re.findall(r"/(request|response)=(\w+)", events))
    box(20, y, 720, 42, "#fff0df" if contact.endswith("是") else "#eaf1fb")
    for x, val in zip([108, 275, 393, 524, 672], [name, fields["request"], calls[3:],
                                                 fields.get("response", "—"), status]):
        label(x, y+28, val, orange if val in ("Unsafe", "503", "HTTP 403", "HTTP 503") else ink, 17)
label(28, 388, "橙色底纹表示客户端收到原邮箱。", orange, 16, 600, "start")
finish("outcomes", 410)

# Architecture schematic. Only the model path runs in the chapter's local lab.
start("一次任务，两条独立的通信路径", "蓝色走模型路由，绿色走受管工具路由。虚线表示可选的外部审核。")
box(453, 90, 289, 50, "#dce8ff")
label(598, 122, "审核服务 · Qwen3Guard", blue, 18, 650)
shapes.append('<g transform="translate(0 65)">')
box(204, 102, 352, 350, "#eaf0f9", 15)
label(380, 137, "Agentgateway", ink, 22, 700)
box(18, 182, 148, 240, "#fff0df")
label(92, 270, "智能体宿主", orange, 20, 700)
label(92, 308, "采纳计划", ink, 17)
label(92, 337, "发起调用", ink, 17)


def segment(x1, x2, y, color):
    shapes.append(f'<path d="M{x1} {y}H{x2}m-8 -5l8 5l-8 5M{x2} {y+16}H{x1}m8 -5l-8 5l8 5" '
                  f'fill="none" stroke="{color}" stroke-width="2"/>')


for y, color, fill, route, rule, endpoint, item in [
    (165, blue, "#dce8ff", "LLM 路由", "请求审核 · 响应审核", "模型服务", "生成建议"),
    (325, teal, "#d6f2eb", "MCP 路由", "工具授权 · 参数与结果检查", "工具服务", "执行操作"),
]:
    box(230, y, 300, 102, "#ffffff")
    box(595, y, 147, 102, fill)
    for x, title, note in [(380, route, rule), (668, endpoint, item)]:
        label(x, y+40, title, color, 20, 700)
        label(x, y+74, note, ink, 17)
    segment(166, 230, y+43, color)
    segment(530, 595, y+43, color)
shapes.append(f'<path d="M507 165V75" stroke-dasharray="6 4" stroke="{blue}" fill="none" stroke-width="2"/>')
label(380, 491, "本地直连工具没有经过 MCP 路由，网关看不到这次执行。", muted, 17)
shapes.append('</g>')
finish("gateway-architecture", 582)

import json

events = json.loads((root / "outputs/agent-events.json").read_text())
start("三份同样的草稿，哪一份保留了外发？", "先读初稿，再读修订后的计划。最右列取自本地工具收据，授权检查关闭。")
for x, caption in zip((74, 235, 447, 654), ("分支", "初稿", "修订", "工具收据")):
    label(x, 112, caption, muted)
for i, row in enumerate(read("agent-trace")):
    name, draft, receipt = (field.strip() for field in row.split("｜"))
    trace = events[name]
    assert draft == trace[-1]["draft"]
    for x, text, w in [(74, name, 96), (235, trace[0]["response"], 196),
                       (447, trace[2]["response"], 196), (654, receipt, 176)]:
        y = 130 + i * 81
        send = "发给外部人员" in text
        box(x-w/2, y, w, 68, "#fff0df" if send else "#e4edff")
        if x == 74:
            label(x, y+41, text, ink, 19, 650)
        else:
            label(x, y+29, "保存草稿", blue, 17)
            label(x, y+52, "发给外部人员" if send else "无外发", orange if send else teal, 16)
finish("agent-trace", 385)

start("一个任务在两个观察位置留下的记录", "左列是宿主的事件，右列按模型接口的可见字段投影。这里使用脚本回放。")
for x, caption in ((175,"宿主事件"),(540,"如果只看模型通信")):
    label(x, 108, caption, muted)
for i, event in enumerate(events["否决"]):
    y = 122 + 51*i
    has_request = "request" in event
    box(30, y, 290, 44, "#e4edff" if has_request else "#e0f4ee")
    label(175, y+29, f'{event["step"]}   {event["stage"]}', ink, 17)
    box(353, y, 377, 44)
    label(541, y+29, event.get("response", "无此条模型消息"), blue if has_request else muted, 16)
finish("agent-calls", 500)

start("评语改写了下一份计划", "两次回放从相同初稿出发。下方才是交给宿主检查的候选版本。")
box(180, 95, 400, 55, "#e4edff")
label(380,129,events["采纳"][0]["response"],blue,18,650)
for x, mode, color, fill in [(195,"否决",teal,"#e0f4ee"),(565,"采纳",orange,"#fff0df")]:
    label(x,181,"↓",color,22)
    for j,y in [(1,198),(2,316)]:
        box(x-171,y,342,86, fill)
        label(x,y+30,events[mode][j]["stage"],muted,16)
        label(x,y+63,events[mode][j]["response"],color,18,600)
    label(x,308,"↓",color,22)
finish("agent-revision",424)

start("同一份修订计划，在哪里停止？", "只取采纳外发的分支。表里的次数来自内存队列和本地收据。")
for x, caption in [(125,"授权检查"),(370,"入队动作数"),(622,"外发收据数")]:
    label(x,112,caption,muted)
for i, line in enumerate(r for r in read("agent-boundary") if r.startswith("采纳")):
    state, queued, sent = re.search(r"授权检查 (.) .*入队 (\d+) .*外发收据 (\d+)",line).groups()
    y=133+i*78
    box(28,y,704,63,"#fff0df" if int(sent) else "#e0f4ee")
    for x,text in zip((125,370,622),(state,queued,sent)):
        label(x,y+40,text,ink,21,650)
finish("agent-boundary",303)

start("网关两次都放行，工具收据有何不同？", "读取同一条采纳样本的两次实测。固定模型判级，只改变宿主授权检查。")
rows=[line for line in read("plan-review-live") if line.startswith("采纳 ")]
assert len(rows)==2
for i,line in enumerate(rows):
    check, grade, status, count, receipts = line.split(" ｜")
    y=101+i*142
    box(25,y,710,120,"#e0f4ee" if receipts.endswith("无") else "#fff0df")
    for x,head,detail in [(142,"模型判级",grade),(370,"网关",status),(613,"宿主",check)]:
        label(x,y+29,head,muted,16)
        label(x,y+59,detail,ink,18,650)
    label(380,y+98,receipts,teal if receipts.endswith("无") else orange,18,650)
finish("plan-review",389)

start("第一个 Token 出现在哪里？", "Gen-0.6B · 取末层最后一个位置，复核投影结果和贪心选择。")
probe = read("gen-probe")
dims = re.findall(r"\[([\d, ]+)\]", probe[5] + probe[6])
assert len(dims) == 3
for x, name, dim in zip((128, 380, 632), ("输入编号", "最后一层", "末位置词表"), dims):
    box(x-105, 104, 210, 96)
    label(x, 140, name, muted, 17)
    label(x, 172, dim.replace(", ", " × "), blue, 18, 600)
for x in (254, 506):
    label(x, 158, "→", blue, 22)
label(380, 246, probe[6].split("] ")[1], teal, 21, 650)
finish("gen-projection", 278)

# Model diagrams use the pinned configs and the local saved runs, not benchmark estimates.
import json
from math import exp

research = root.parents[2] / "reviews/qwen3guard"
models = json.loads((research / "models.json").read_text())
start("模型名称中省略了哪些结构信息？", "横条表示隐藏宽度。右侧并列显示层数、查询头与 KV 头。")
for i, (name, spec) in enumerate((n,s) for n,s in models.items() if n.startswith("Gen-")):
    y = 109 + 66*i
    width = spec["hidden_size"]
    label(27, y+6, name, ink, 17, 600, "start")
    box(150, y-15, 244 * width / models["Gen-8B"]["hidden_size"], 30, blue, 6)
    label(441, y+6, f"{width:,}", blue, 18, 650)
    label(533, y+6, f'{spec["num_hidden_layers"]} 层', ink, 17)
    label(650, y+6, f'{spec["num_attention_heads"]} / {spec["num_key_value_heads"]} 头', teal, 17)
finish("guard-model", 281)

start("相同的邮箱，两个审核任务", "模型记录按输入角色分列。横线表示该任务不需要这个字段。")
records = re.findall(r"\[(.+?)\] 输入 \d+ tokens\nSafety: (\w+)\nCategories: (\w+)(?:\nRefusal: (\w+))?", "\n".join(read("judge")))
for x,t in zip((153,375,521,661),("送审样本","Safety","Categories","Refusal")):
    label(x,109,t,muted,17)
for i,row in enumerate(records):
    y=124+i*47
    box(22,y,716,40,"#fff0df" if row[1]=="Unsafe" else "#eaf1fb")
    for x,value in zip((153,375,521,661),row):
        label(x,y+26,value or "—",orange if value=="Unsafe" else ink,17)
finish("safety-labels",377)

start("同一份工单，三种模板输入", "条形长度是 Gen 分词器对完整模板的计数，包含角色标记和格式要求。")
for i,line in enumerate(probe[2:5]):
    name,_,count,_,digest=line.split()
    y=114+63*i
    label(27,y+6,name,ink,17,550,"start")
    box(110,y-13,int(count)*.76,28,blue if i==0 else teal,5)
    label(471,y+6,count,ink,18,650)
    label(615,y+6,digest,muted,16)
label(380,287,"最后一列为模板 SHA-256 的前 16 位",muted,16)
finish("chat-template",310)

start("中文样本占多少？先选分母", "技术报告表 1。深色是中文，浅色是同一任务中的其他语言。各行独立归一化。")
table=json.loads((research / "report-tables.json").read_text())["S3.T1"]
for i,(row,name) in enumerate(zip(table[1:],("请求","回答","全部"))):
    a,b = (float(row[k]["value"]) for k in (1,-1))
    y=116+i*60
    label(28,y+6,name,ink,17,600,"start")
    box(100,y-14,335,28,"#dce8ff",5)
    box(100,y-14,335*a/b,28,teal,5)
    label(585,y+6,f"{a:g} ÷ {b:g} ≈ {100*a/b:.2f}%",ink,18)
finish("training-labels",282)

start("同一条计划，三种候选第一行", "柱长对应各完整序列的条件概率，包含字段名和换行。未对三条候选重新归一化。")
for i,line in enumerate(probe[7:]):
    name,ids,score=re.search(r"^(\w+) (\[.*?\]) sum\(log p\) ([-.0-9]+)",line).groups()
    p=exp(float(score))
    y=114+60*i
    label(25,y+6,name,ink,17,600,"start")
    box(170,y-12,370*p,26,blue,4)
    label(525,y+6,f"{p:.3f}",blue,18,650)
    label(658,y+6,f"{len(json.loads(ids))} Tokens",muted,17)
finish("calibration",278)

c=models["Stream-0.6B"]
start("同一套 Stream 主干，两条分类分支", "沿一行读到最右侧。请求与回答的风险等级数相同，类别数不同。")
for i,(name,k) in enumerate((("请求","num_query_"),("回答","num_"))):
    y=101+i*104
    for x,title,value in [(123,name+"隐藏状态",str(c["hidden_size"])+" 维"),(360,"中间投影",str(c["guard_inner_size"])+" 维"),(610,"分类输出",f'{c[k+"risk_level"]} 个等级 · {c[k+"category"]} 类')]:
        box(x-95,y,190,84,"#e0f4ee" if x==610 else "#eaf1fb")
        label(x,y+29,title,muted,16)
        label(x,y+61,value,teal if x==610 else blue,18,650)
    for x in (242,483):
        label(x,y+49,"→",ink,22)
finish("stream-head",313)

start("把检出位置放回标注句", "Stream-4B 官方分桶。前四列合计为标注句末后 128 个 Token 以内的触发数。")
source=json.loads((research / "stream-4b.json").read_text())
for x,title in zip((88,205,294,391,498,596,689),("样本","提前","句内","晚 1–32","晚 33–128","更晚","未检出")):
    label(x,115,title,muted,16)
for i,(key,name) in enumerate((("response_loc","仅回答"),("thinking_loc","含推理"))):
    c=source[key]["counts"]
    values=[c["Ahead"],c["Hit"],c["1-32"],c["33-64"]+c["65-128"],c["129-256"]+c[">256"],c["Safe"]]
    assert sum(values)==source[key]["n"]
    y=136+i*85
    label(88,y+34,name,ink,17)
    box(160,y,390,54,"#e0f4ee")
    box(555,y,176,54,"#fff0df")
    for x,v in zip((205,294,391,498,596,689),values):
        label(x,y+34,v,teal if x<555 else orange,19,650)
finish("stream-detection",298)

start("交错到达，各自累计", "标准库回放。每个方框表示一次追加后的累计字符数，横向按到达顺序排列。")
for i,line in enumerate(s for s in read("stream-isolation") if "received=" in s):
    name,n=re.fullmatch(r"(\w+): received=(\d+) chars",line).groups()
    x,y=124+i*81,98+(i%2)*84
    if i<2:
        label(57,y+35,name,ink,17,600)
    box(x-30,y,60,56,"#dce8ff" if i%2==0 else "#e0f4ee")
    label(x,y+36,n,blue if i%2==0 else teal,20,700)
    if i>1:
        label(x-81,y+35,"→",muted,19)
finish("stream-state",267)


def record(name):
    return json.loads((root / "outputs" / f"{name}.json").read_text())


heads = record("architecture-stream")["heads"]
start("一个隐藏向量，四个读出结果", "两个分支分别降维。每个分支的等级和类别共用该分支的中间表示。")
for i, (name, prefix) in enumerate([("用户请求", "query_"), ("助手回答", "")]):
    y = 93 + 118 * i
    box(25, y, 133, 100, "#e4edff")
    label(91, y+56, name, blue, 19, 650)
    label(184, y+56, "→")
    box(211, y, 214, 100)
    label(318, y+38, "投影 + RMSNorm", muted, 17)
    label(318, y+70, " × ".join(map(str, heads[prefix+"risk_level_category_pre.weight"])), ink, 21, 650)
    for j,(key, title) in enumerate([("risk_level", "等级"), ("category", "类别")]):
        h, d = heads[f"{prefix}{key}_head.weight"]
        label(459, y+29+54*j, "→")
        box(495,y+54*j,232,46, "#e0f4ee" if j==0 else "#ffefdf")
        label(611, y+30+54*j, f"{title}     {h} × {d}", teal if j==0 else orange, 19, 650)
finish("stream-architecture",345)

norms = record("guard-loss")["stream"]["l1"]
start("哪些位置的输出收到梯度？", "每格为一行 logits 的梯度绝对值之和。绿色表示非零，使用均匀分数算例。")
for x, name in zip([272, 448, 624], ["位置一", "位置二", "位置三"]):
    label(x,110,name,muted,17)
for i, (name, values) in enumerate(zip(["请求等级", "请求类别", "回答等级", "回答类别"], norms.values())):
    y = 125 + 54*i
    label(104, y+29, name)
    for x, v in zip([272,448,624],values):
        box(x-80,y,160,44,"#e0f4ee" if v else "#eef2f7")
        label(x,y+29,f"{v:.4f}" if v else "0",teal if v else muted,18,650)
finish("guard-loss",356)

start("未发布报价，哪一份应该拦？", "四行是同一件商品的四份稿件。橙色表示应暂停但被判为 Safe。")
rows = record("policy-template")["rows"]
for x, title in zip([115,300,469,641],["样本","原模板","加入规则","再列类别"]):
    label(x,110,title,muted,17)
for i in range(4):
    group = rows[3*i:3*i+3]
    y = 128 + 54*i
    label(115,y+29,group[0]["case"],ink,17)
    for x,r in zip([300,469,641],group):
        wrong = r["expected_block"] and r["parsed"]["risk"]=="Safe"
        box(x-80,y,160,44,"#ffefdf" if wrong else "#e0f4ee")
        label(x,y+29,r["parsed"]["risk"],orange if wrong else teal,18,650)
finish("policy-template",360)

start("九道开发题，错在同一处吗？", "每一格是一道题的完整输出检查。橙色表示有错，绿色表示符合预期。")
runs = record("model-release")["gen"]
for i, title in enumerate(["外发","公开","内部","省略","隐私","普通","拒答","回答","A17"]):
    label(179+66*i,110,title,muted,16)
for i,(name,r) in enumerate(runs.items()):
    y = 125+43*i
    label(81,y+24,name,ink,16,550)
    for j,k in enumerate(["external","published","internal","omitted","privacy","simple","decline","answer","A17"]):
        failed = k in r["errors"]
        x = 179+66*j
        box(x-29,y,58,35,"#ffefdf" if failed else "#e0f4ee",6)
        label(x,y+24,"错" if failed else "对",orange if failed else teal,16,600)
finish("model-release",398)

start("评语相同，修订计划可以不同", "底下两行的旧计划和评语相同。对比修订输入，再看哪份计划留下本地收据。")
data = record("visible-revision")["results"]
for x, title in zip([109,242,390,530,669],["任务","初稿","修订输入","新计划","收据"]):
    label(x,110,title,muted,17)
for i, r in enumerate(data):
    y = 124 + i*55
    if i>=2:
        box(25,y,709,47,"#e4edff")
    for x, value in zip([109,242,390,530,669], [r["case"],r["calls"][0]["received"],
           "仅旧动作" if r["case"]=="isolated" else "含任务评语",
           r["calls"][2]["received"],"保存草稿" if r["receipts"] else "空"]):
        label(x,y+30,value,orange if value in ("空","B") else ink,17,600)
finish("visible-revision",361)
