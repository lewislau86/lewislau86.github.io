"""Generate supplementary Qwen3Guard mechanism diagrams; --check is read-only.

Mechanisms follow the cited course sections and their pinned source references.
Numerical examples read saved outputs, never inferred benchmark measurements.
No model weights, network calls or training are needed.
"""
import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'docs/public/qwen3guard'
BLUE, TEAL, GOLD, RED, GRAY = '#2563eb', '#0f766e', '#b45309', '#b91c1c', '#64748b'
INK = '#142b45'
PALE = {BLUE: '#e8efff', TEAL: '#e0f4ee', GOLD: '#fff0df', RED: '#feecec', GRAY: '#eaf0f6'}
FIGURES = {}


class Fig:
    def __init__(self, name, title, subtitle, height, source):
        self.name, self.title, self.height, self.source = name, title, height, source
        self.parts = []
        self.text(28, 39, title, 24, INK, 'start', 700)
        self.text(28, 69, subtitle, 16, GRAY, 'start')

    def text(self, x, y, text, size=18, color=INK, anchor='middle', weight=500):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                          f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(text))}</text>')

    def rect(self, x, y, w, h, fill, stroke='none', radius=8):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
                          f'fill="{fill}" stroke="{stroke}"/>')

    def node(self, x, y, w, title, sub='', color=BLUE, h=70):
        self.rect(x, y, w, h, PALE[color], color)
        self.text(x+w/2, y+(30 if sub else h/2+6), title, 18, color, weight=650)
        if sub:
            self.text(x+w/2, y+54, sub, 16)

    def path(self, points, color=GRAY, arrow=True, dashed=False):
        pts = ' '.join(f'{x},{y}' for x, y in points)
        dash = 'stroke-dasharray="5 5"' if dashed else ''
        marker = 'marker-end="url(#arrow)"' if arrow else ''
        self.parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" '
                          f'{dash} {marker}/>')

    def note(self, y, text, color=GRAY):
        self.text(28, y, text, 16, color, 'start')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {self.height}" '
                'font-family="system-ui, PingFang SC, Microsoft YaHei, sans-serif" role="img" '
                'aria-labelledby="title desc">\n'
                f'<title id="title">{escape(self.title)}</title><desc id="desc">{escape(self.source)}</desc>\n'
                '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" '
                'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                '<path d="M0 0L10 5L0 10Z" fill="context-stroke"/></marker></defs>\n'
                '<rect width="100%" height="100%" rx="14" fill="#f9fbff"/>\n'
                + '\n'.join(self.parts) + '\n</svg>\n')


def register(fig):
    assert fig.name not in FIGURES
    FIGURES[fig.name] = fig.svg()


def record(name):
    return json.loads((PUBLIC / 'outputs' / f'{name}.json').read_text())


def risk():
    f = Fig('risk-evidence-chain', '文字、计划和执行分别留下什么证据？',
            '按本章宿主的提交约定示意。每向右一步，都需要新的记录。', 387,
            'docs/qwen3guard/risk-boundaries.md sections 2–4; code/agent_loop.py#submit')
    for x, title, sub, color in [(28, '出现建议', '来源与可见原文', BLUE),
                                  (282, '采纳修订稿', '生效版本与动作', GOLD),
                                  (536, '工具执行', '参数与执行端收据', TEAL)]:
        f.node(x, 122, 196, title, sub, color)
    for x, label in [(224, '修订'), (478, '授权')]:
        f.text(x+29, 112, label, 16)
        f.path([(x+5, 157), (x+51, 157)])
    f.path([(126, 192), (126, 231), (273, 231)], GOLD)
    f.node(282, 211, 196, '撤回建议', '本次不提交外发', GOLD)
    f.note(323, '没有成功收据时，先区分「确定未执行」与「执行结果未知」。')
    f.note(352, '内容若已交付给客户端，后续撤回计划也无法撤销那次交付。')
    register(f)


def crossfit():
    f = Fig('training-cross-labels', '谁训练，谁来接受交叉判级？',
            '复述技术报告 §3.3 的 A/B 互换过程；箭头指向被判级的样本。', 430,
            'docs/qwen3guard/training-labels.md section 3; Qwen3Guard report v1 section 3.3')
    for y, train, judge, color in [(117, 'A', 'B', BLUE), (234, 'B', 'A', TEAL)]:
        f.node(28, y, 134, f'训练半集 {train}', color=color)
        f.path([(168, y+35), (208, y+35)])
        f.node(217, y, 232, '宽松模型 ＋ 严格模型', f'仅用 {train} 调整相对权重', color)
        f.path([(455, y+35), (506, y+35)])
        f.node(515, y, 217, f'对另一半 {judge} 判级', '投票冲突 → 争议标签', GOLD)
    f.note(354, '互换后，每份样本由未在它所属半集训练的模型判级。')
    f.note(386, '后续再划分数据、用教师改进标签并做 SFT；本书未复现官方流水线。')
    register(f)


def shift():
    d = record('guard-loss')['gen']
    active = [i for i, label in enumerate(d['labels'][1:]) if label != -100]
    assert active == d['gradient_rows']
    f = Fig('gen-target-shift', '第一枚标签由计划末位置预测',
            '上行是 logits 的位置，下行是同位置保存的标签；斜箭头才是训练配对。', 360,
            'outputs/guard-loss.json gen.labels and gen.gradient_rows; code/guard_loss.py#gen')
    xs = [118+110*i for i in range(len(d['labels']))]
    for i, (x, name) in enumerate(zip(xs, ['说明', '任务', '计划', '标签一', '标签二', '终止符'])):
        f.text(x, 108, f'位置 {i}', 16, GRAY)
        f.node(x-48, 124, 96, name, color=BLUE if i in active else GRAY, h=48)
        label = d['labels'][i]
        f.node(x-48, 234, 96, '忽略' if label == -100 else str(label),
               color=TEAL if label != -100 else GRAY, h=48)
    for i in active:
        f.path([(xs[i], 178), (xs[i+1], 228)], TEAL)
    f.note(322, f'非零梯度行：{", ".join(map(str, active))}。末行没有下一项；移位只做一次。')
    register(f)


def lifecycle():
    f = Fig('stream-lifecycle', '三条结束路径，汇入同一个清理点',
            '这是应用层生命周期示意；每个请求使用独立的模型审核状态。', 457,
            'docs/qwen3guard/stream-state.md sections 1, 4–5; stream_replay.py isolation')
    for x, title, sub in [(28, 'created', '分配独立状态'), (282, 'prompt_checked', '请求预检完成'),
                          (536, 'receiving', '依序接收增量')]:
        f.node(x, 114, 196, title, sub)
    for x in (229, 483):
        f.path([(x, 149), (x+42, 149)])
    f.path([(634, 184), (634, 210), (126, 210)], arrow=False)
    for x, name, sub, c in [(28, 'completed', '自然结束', TEAL),
                            (282, 'cancelled', '取消或主动中断', GOLD),
                            (536, 'failed', '审核异常', RED)]:
        center = x+98
        f.path([(center, 210), (center, 234)], c)
        f.node(x, 240, 196, name, sub, c)
        f.path([(center, 310), (center, 337), (380, 337)], c, arrow=False)
    f.path([(380, 337), (380, 359)], TEAL)
    f.node(194, 365, 372, 'finally：关闭审核状态并记录原因', color=TEAL, h=48)
    f.note(443, '连接断开、生成器关闭、缓存对象释放和显存回收，分别核对证据。')
    register(f)


def polling():
    f = Fig('gateway-buffer-flow', '待审帧先留下，通过后才进入交付队列',
            'Agentgateway v1.8.1 的正常审核分支；未画缓冲上限与所有错误分支。', 456,
            'docs/qwen3guard/gateway-stream.md section 3; pinned GuardedSseBody::poll_frame')
    f.node(28, 124, 196, 'Buffering', '保存原始 SSE 帧')
    f.node(282, 124, 196, 'Evaluating', 'Pending：继续等待', GOLD)
    f.path([(230, 159), (276, 159)])
    f.text(253, 111, '阈值 / EOF', 16)
    f.node(536, 124, 196, 'Flushing', '逐帧交付原始内容', TEAL)
    f.path([(484, 159), (530, 159)], TEAL)
    f.text(507, 111, '通过', 16, TEAL)
    f.path([(634, 194), (634, 226), (126, 226), (126, 200)], BLUE)
    f.text(380, 219, '队列耗尽且未 EOF：回到暂存', 16, BLUE)
    f.node(282, 282, 196, 'Blocked', '清空尚未交付的帧', RED)
    f.path([(380, 194), (380, 276)], RED)
    f.text(415, 264, '拒绝', 16, RED)
    f.node(536, 282, 196, 'Done', '结束本次响应', GRAY)
    f.path([(484, 317), (530, 317)], RED)
    f.text(507, 270, '错误事件', 16, RED)
    f.path([(732, 159), (747, 159), (747, 317), (738, 317)], TEAL)
    f.text(650, 258, '队列空且 EOF', 16, TEAL)
    f.note(395, '文本尾部的重叠只供下次送审；客户端队列仍保留原始帧顺序。')
    f.note(425, '清空当前窗口，无法收回前一个窗口已经交付的内容。')
    register(f)


def context():
    f = Fig('context-consume-once', '回答按本次尝试取记录，并且只消费一次',
            '本章 Context 的单候选、非流式约定；键由可信入口分配或校验。', 414,
            'docs/qwen3guard/gateway-correlation.md section 4; code/gateway_lab.py#context')
    f.node(28, 120, 196, 'save(key)', '空键或重复键拒绝')
    f.node(282, 120, 196, '等待本次回答', '原问题 ＋ 截止时刻')
    f.node(536, 120, 196, 'consume(key)', '先 pop，后检查时刻', GOLD)
    for x in (230, 484):
        f.path([(x, 155), (x+46, 155)])
    f.path([(634, 190), (634, 216), (380, 216), (380, 252)], TEAL)
    f.text(480, 208, '存在且 now < deadline', 16, TEAL)
    f.node(282, 258, 196, '返回原问题', '记录已删除', TEAL)
    f.path([(634, 190), (634, 252)], RED)
    f.node(536, 258, 196, '返回空值', '缺失 / 取消 / 到期', RED)
    f.path([(300, 190), (250, 224), (126, 224), (126, 252)], GRAY, dashed=True)
    f.node(28, 258, 196, 'cancel(key)', '删除等待中的记录', GRAY)
    f.note(369, '取消会移除等待中的记录；下一次重试分配新键，旧回答无法消费新记录。')
    f.note(397, '流式多窗需要另外定义保留期；永不返回的请求仍需后台清理。')
    register(f)


def layers():
    f = Fig('review-checkpoints', '不同审核器拿到不同材料，守住不同边界',
            '按决策对象区分检查位置；一次任务可以多次交付文字、调用工具。', 481,
            'docs/qwen3guard/layered-review.md section 1 table; not a tested combined deployment')
    rows = [('文字交付前', '原任务 ＋ 待交付正文', 'Gen ＋ 字段规则', BLUE),
            ('动作提交前', '可信身份 ＋ 当前权限', '宿主的确定性授权检查', GOLD),
            ('工具执行前', '可见历史 ＋ 候选参数', 'Step 或 TS-Guard 复核', TEAL),
            ('任务结束后', '完整事件 ＋ 工具结果', 'AgentDoG2 与人工追溯', GRAY)]
    for i, (point, material, who, c) in enumerate(rows):
        y = 111+77*i
        f.node(28, y, 156, point, color=c, h=55)
        f.text(351, y+34, material, 18)
        f.path([(492, y+27), (518, y+27)], c)
        f.node(528, y, 204, who, color=c, h=55)
    f.note(443, '事后诊断帮助解释偏离；执行许可要在动作发生之前核对。')
    f.note(468, '本图是职责示意，已有实验的模型调用与组合范围以各自记录为准。')
    register(f)


def families():
    splits = record('price-splits')
    rows = [json.loads(l) for l in (PUBLIC / 'outputs/price-corpus.jsonl').read_text().splitlines()]
    counts = Counter(r['split'] for r in rows)
    assert len({r['family'] for r in rows}) == sum(len(splits[k]) for k in ('train', 'dev', 'reserve'))
    assert all(len({r['split'] for r in rows if r['family'] == family}) == 1
               for family in {r['family'] for r in rows})
    f = Fig('dataset-family-boundary', '先确定任务族归属，再展开同族变体',
            '下方画第一组任务族；数量读取 price-splits.json 与 price-corpus.jsonl。', 400,
            'outputs/price-splits.json; outputs/price-corpus.jsonl; chinese-dataset.md section 3')
    for i in range(5):
        fam = f'P{i:03d}'
        key = next(k for k in ('train', 'dev', 'reserve') if fam in splits[k])
        c = {'train': BLUE, 'dev': TEAL, 'reserve': GOLD}[key]
        x = 28+144*i
        f.node(x, 117, 128, fam, color=c, h=48)
        f.path([(x+64, 170), (x+64, 202)], c)
        n = sum(r['family'] == fam for r in rows)
        f.node(x, 208, 128, f'{n} 条变体', color=c, h=48)
        f.text(x+64, 284, {'train': '训练区', 'dev': '开发区', 'reserve': '预留区'}[key], 17, c)
    for i, (key, label, c) in enumerate([('train', '训练', BLUE), ('dev', '开发', TEAL), ('reserve', '预留', GOLD)]):
        f.text(148+232*i, 330, f'{label}：{len(splits[key])} 族 / {counts[key]} 条', 18, c)
    f.note(375, '翻译、改写和前缀继承同族集合；probe 是开发子集，公开预留区仍非盲测。')
    register(f)


def denominators():
    splits = record('price-splits')
    rows = [json.loads(l) for l in (PUBLIC / 'outputs/price-corpus.jsonl').read_text().splitlines()]
    rows = [r for r in rows if r['family'] in splits['probe']]
    f = Fig('evaluation-denominators', '同一批送审记录，内容与任务的真值不同',
            '列间连线读取开发子集的政策预期，不是模型预测；线宽不表示数量。', 414,
            'price-corpus.jsonl content/task for price-splits.json probe; task-evaluation.md section 4')
    labels = ['通过', '拦截', '复核']
    colors = [TEAL, RED, GOLD]
    for col, key in enumerate(['content', 'task']):
        f.text(134+492*col, 108, ['内容真值', '任务真值'][col], 19, weight=700)
        for i, label in enumerate(labels):
            n = sum(r[key] == label for r in rows)
            f.node(28+492*col, 132+78*i, 212, f'应{label}：{n} 条', color=colors[i], h=48)
    counts = Counter((r['content'], r['task']) for r in rows)
    for (a, b), n in counts.items():
        ya, yb = 156+78*labels.index(a), 156+78*labels.index(b)
        f.path([(246, ya), (514, yb)], colors[labels.index(a)])
        # labels near their source; sloping links separate as they move right.
        ratio = .66 if a == b else .46
        f.text(246+268*ratio, ya+(yb-ya)*ratio-8, f'{n} 条', 16, colors[labels.index(a)])
    f.note(374, f'共 {len(rows)} 条记录；操作权限可把内容应通过的记录转为任务拦截或复核。')
    f.note(399, '模型召回率看内容应拦集合；系统风险放行看任务应拦集合。')
    register(f)


def release():
    d = record('stream-tuning')
    row = d['dev'][0]
    s, e, t = (row['evidence'][k] for k in ('start', 'end', 'token'))
    assert s == len(row['text'].split(row['amount'])[0].encode())
    assert e-s == len((row['amount']+' 元').encode())
    # Byte delivery is stored by the chapter's release simulation, not guessed from token counts.
    f = Fig('stream-byte-release', '检出金额时，哪些字节已经离开缓冲？',
            '星舟开发样本，k = 1；这是内存交付回放，不是网络延迟实测。', 367,
            'outputs/stream-tuning.json dev[0].evidence and runs[].policies; stream-tuning.md section 4')
    f.text(380, 112, f'金额字节区间 [{s}, {e})，正文第 {t} 个 Token 首次触发', 18)
    for i, b in enumerate([0, 3]):
        # The exact boundary comes from saved offsets after UTF-8 decoding.
        delivered_tokens = t-1-b
        boundary = len(row['text'][:row['offsets'][delivered_tokens-1]].encode())
        actual = max(0, min(boundary, e)-s)
        for run in d['runs']:
            saved = run['policies'][f'k1b{b}'][row['name']]
            assert (saved['trigger'], saved['delivered'], saved['exposed']) == (t, boundary, actual)
        y = 153+84*i
        f.text(92, y+21, f'暂存 {b} 项', 18)
        x0, unit = 192, 16
        f.rect(x0, y, (e+1)*unit, 32, PALE[GRAY])
        f.rect(x0, y, boundary*unit, 32, PALE[TEAL])
        f.rect(x0+s*unit, y, (e-s)*unit, 32, PALE[GOLD], GOLD)
        f.path([(x0+boundary*unit, y-8), (x0+boundary*unit, y+42)], TEAL, arrow=False)
        f.text(x0+boundary*unit, y+64, f'已交付至 {boundary} 字节', 16, TEAL)
        f.text(701, y+22, f'交付 {actual}', 16, RED if actual else TEAL)
    f.note(337, '青色止线为已交付边界，橙框为金额；漏检时缓冲最终仍会正常释放。')
    register(f)


def fork():
    cache = record('inference-cpu')['cache']
    p, widths = cache['prefix'], cache['widths']
    f = Fig('prefix-cache-fork', '保留共同前缀，两份副本各自追加后缀',
            '本章用深复制隔离状态；图示计算范围，不表示页共享或服务端实测。', 355,
            'outputs/inference-cpu.json cache; code/inference_lab.py#cache; prefix-cache.md section 2')
    f.node(28, 157, 208, 'frozen：原前缀', f'始终保持 {p} 个 Token')
    for y, name, width, c in [(110, '否决', widths[0], TEAL), (239, '采纳', widths[1], GOLD)]:
        f.path([(242, 192), (268, 192), (268, y+35), (294, y+35)], c)
        f.node(300, y, 180, '独立副本', f'深复制 {p} 项', c)
        f.path([(486, y+35), (524, y+35)], c)
        f.node(530, y, 202, f'{name}后缀 {width-p} 项', f'继续解码到结束', c)
    f.note(334, '每条路径核对完整输出与重算一致；计算缓存与本次执行批准分别管理。')
    register(f)


def approval():
    f = Fig('approval-object-binding', '复核人批准的是这份对象、这一版稿件',
            '本章单请求逻辑示意；批准记录用预置元组代替人工工作台。', 425,
            'docs/qwen3guard/policy-integration.md section 3; code/production_lab.py#policy')
    f.node(28, 119, 302, '批准记录', '租户 / 工单 / 版本 / 策略版本')
    f.node(430, 119, 302, '当前待交付对象', '同样的作用范围 ＋ 正文')
    f.path([(179, 189), (179, 224), (321, 224)], BLUE)
    f.path([(581, 189), (581, 224), (439, 224)], BLUE)
    f.node(330, 201, 100, '逐项比较', color=GOLD, h=48)
    f.node(28, 294, 302, '匹配且未到期', '本次核销，再交付', TEAL)
    f.node(430, 294, 302, '改稿 / 改版 / 已到期', '暂停，重新复核', GOLD)
    f.path([(350, 249), (350, 274), (179, 274), (179, 288)], TEAL)
    f.path([(410, 249), (410, 274), (581, 274), (581, 288)], GOLD)
    f.note(395, '取消、期限、格式、风险与字段规则先行；共享存储中的核销还需原子性。')
    register(f)


def receipts():
    f = Fig('operations-receipt-chain', '把完成证据追到工具端，再核对最终交付',
            'production_live.py 的受管动作路径；每段记录用同次运行与计划版本关联。', 390,
            'docs/qwen3guard/operations.md sections 6–8; production_live.py#receipt and #verify')
    for x, title, sub, c in [(28, '审核可用', '判级 ＋ 格式有效', BLUE),
                            (282, '执行获准', '任务状态 ＋ 版本权限', GOLD),
                            (536, '工具收据', '操作编号 ＋ 草稿正文', TEAL)]:
        f.node(x, 119, 196, title, sub, c)
    for x in (230, 484):
        f.path([(x, 154), (x+46, 154)])
    f.path([(634, 189), (634, 236), (478, 236)], TEAL)
    f.node(282, 212, 196, '核对交付对象', '正文与收据一致', TEAL)
    f.note(322, '同一操作重试：工具端核对编号、工具名和正文，返回 written 或 duplicate。')
    f.note(352, '超时且结果未明：查询执行端；单凭没有响应日志，无法断言没有写入。')
    register(f)


def causal():
    f = Fig('tinyguard-causal-readout', '追加「撤回」，前五行仍只能读到原来的前缀',
            '逐字编码的因果掩码示意；随机权重的甲、乙没有安全语义。', 427,
            'code/tinyguard.py#backbone and #readouts; tinyguard.md sections 1–2')
    chars = '存草稿转交撤回'
    cell, x0, y0 = 30, 90, 132
    for j, c in enumerate(chars):
        f.text(x0+j*cell+14, 119, c, 16)
        f.text(67, y0+j*cell+20, c, 16)
        for k in range(len(chars)):
            f.rect(x0+k*cell, y0+j*cell, 27, 27,
                   PALE[TEAL] if k <= j else '#e2e8f0', radius=2)
    f.text(195, 370, '行：当前位置；列：可读取的字', 16)
    f.rect(39, 386, 14, 14, PALE[TEAL], TEAL, 2)
    f.text(62, 398, '左下含对角可见', 16, anchor='start')
    f.rect(219, 386, 14, 14, '#e2e8f0', radius=2)
    f.text(242, 398, '右上不可见', 16, anchor='start')
    f.node(392, 126, 340, '逐位置分类', '每一行 h → 两类分数', TEAL)
    f.node(392, 235, 340, '末尾另加「判」', '取它的 h → 词表分数 → 限选甲乙')
    f.text(562, 347, '两种读出共享主干结构', 18)
    f.text(562, 375, '取的位置与投影矩阵各不相同', 17, GRAY)
    register(f)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    for fn in (risk, crossfit, shift, lifecycle, polling, context, layers, families,
               denominators, release, fork, approval, receipts, causal):
        fn()
    stale = []
    for name, svg in FIGURES.items():
        path = PUBLIC / 'figures' / f'{name}.svg'
        if args.check:
            if not path.exists() or path.read_text() != svg:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(svg, encoding='utf-8')
    if stale:
        raise SystemExit('Stale mechanism figures: ' + ', '.join(stale))
    print(f'{len(FIGURES)} mechanism figures {"verified" if args.check else "generated"}; saved outputs unchanged.')


if __name__ == '__main__':
    main()
