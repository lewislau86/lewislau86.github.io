#!/usr/bin/env python3
"""把《从 Strata 学推理系统》导入为本站的原生 VitePress 页面。

上游：https://github.com/Jackwwg83/strata-inference-textbook
许可：正文与课程内容 CC BY-SA 4.0，教学代码（src/、scripts/、labs/）MIT，摘编的 Strata 源码保留上游 MIT。

用法（需要 Node.js 20+，上游构建不需要 npm install）：
    git clone https://github.com/Jackwwg83/strata-inference-textbook /tmp/strata
    git -C /tmp/strata checkout 0edfde0a392654808e24bf34fa6d45aa3e343019
    python3 scripts/import-strata-textbook.py /tmp/strata

做的事情：
- 在上游目录运行 `node scripts/build.cjs`，从构建出的 dist/index.html 读出整本书的数据
  （正文已经过上游的术语标注：<dfn data-term> 与 <span class="term-ref" data-term>）；
- 28 章、两个专栏共 10 篇、14 个实验、源码地图、术语表、授课材料、课程关联图各写成一页，
  放在 docs/strata-inference/，侧栏写到 docs/.vitepress/strata-inference-sidebar.json；
- 站内链接（#chapter/05/sec-2、#deepinfer/pd-kv 等）改写成本站地址，[S13] 这类出处编号链接到源码地图；
- 自测题和开放题按本站习惯写成“题目 + 折叠答案”；章节笔记、书签由本站的阅读工具提供；
- 交互图沿用上游的教学代码：复制到 docs/public/strata-inference/widget/，由 widget.html 单独挂载，
  页面里由 theme/strata/StrataBook.vue 按需嵌入（静态图仍保留在正文里）；
- 术语浮窗的数据写到 docs/public/strata-inference/terms.json。
只调整排版和交互方式，不改动正文文字。
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'strata-inference'
PUB = ROOT / 'docs' / 'public' / 'strata-inference'
SIDEBAR = ROOT / 'docs' / '.vitepress' / 'strata-inference-sidebar.json'
BASE = '/strata-inference'
UPSTREAM = 'https://github.com/Jackwwg83/strata-inference-textbook'
UPSTREAM_COMMIT = '0edfde0a392654808e24bf34fa6d45aa3e343019'
GENERATED = f'# 由 scripts/import-strata-textbook.py 从上游教材（{UPSTREAM_COMMIT[:7]}）生成，请勿手改'

# 章节文件名：编号 + 主题（编号沿用原书，便于对照）
SLUGS = {
    '01': 'token-journey', '02': 'tokens-and-sampling', '03': 'tensors-and-memory', '04': 'quantization',
    '05': 'performance-first-principles', '06': 'model-loading', '07': 'model-layer', '08': 'attention-gqa-sparse',
    '09': 'gated-deltanet', '10': 'moe', '11': 'ple-and-ngram', '12': 'expert-cache', '13': 'cpu-gpu',
    '14': 'pinned-memory-dma', '15': 'gpu-kernels', '16': 'prefill', '17': 'kv-capacity',
    '18': 'speculative-decoding', '19': 'draft-length', '20': 'prefix-reuse', '21': 'two-gpus',
    '22': 'portability', '23': 'token-to-api', '24': 'lifecycle', '25': 'scheduler',
    '26': 'correctness-testing', '27': 'performance-experiments', '28': 'course-project',
}

# 交互图在 iframe 里的主题：配色换成本站的（VitePress 默认主题 + 站点主色），去掉网格与发光
WIDGET_CSS = """/* 由 scripts/import-strata-textbook.py 生成：交互图换成本站配色 */
:root{
  --bg:#ffffff;--paper:#ffffff;--side:#f6f6f7;--ink:#3c3c43;--muted:#67676c;--line:#e2e2e3;--frame:#e2e2e3;--rule:#c2c2c4;
  --accent:#336b57;--accent-hot:#336b57;--accent-soft:rgba(51,107,87,.12);--lime:rgba(51,107,87,.2);
  --warn:#9a6a00;--warn-bg:#fdf6e3;--danger:#c0264b;--a2:#b4532a;--a3:#8a6a00;--ok:#2f7d4a;
  --grid1:transparent;--grid2:rgba(60,60,67,.06);--glow:none;--glow-soft:none;--plot:#336b57;--secondary:#b4532a;--shadow:none;
  --mono:ui-monospace,"SF Mono","JetBrains Mono",Menlo,Consolas,"Liberation Mono",monospace;
  --sans:Inter,ui-sans-serif,system-ui,-apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans CJK SC",sans-serif;
  --radius:8px;
}
:root[data-theme=dark]{
  --bg:#1b1b1f;--paper:#1b1b1f;--side:#202127;--ink:#dfdfd6;--muted:#98989f;--line:#3c3f44;--frame:#3c3f44;--rule:#5c5f66;
  --accent:#85cfb1;--accent-hot:#85cfb1;--accent-soft:rgba(133,207,177,.14);--lime:rgba(133,207,177,.24);
  --warn:#e5c76b;--warn-bg:rgba(229,199,107,.08);--danger:#f28b9b;--a2:#ec9f72;--a3:#e5c76b;--ok:#6fd3a0;
  --grid1:transparent;--grid2:rgba(223,223,214,.06);--glow:none;--glow-soft:none;--plot:#85cfb1;--secondary:#ec9f72;--shadow:none;
}
html,body{margin:0;background:transparent!important}
body{font-size:15px;line-height:1.7}
body::before,body::after{content:none!important;display:none!important}
*{text-shadow:none!important}
#strata-widget{padding:1px 0}
.viz{margin:0!important}
.viz-frame{border:1px solid var(--frame)!important;border-radius:8px;overflow:hidden;background:var(--paper)}
.viz-bar{background:var(--side)!important;color:var(--muted)!important}
.viz-bar b{color:var(--ink)!important}
.viz-term{border-radius:6px}
.lab-layout{border:1px solid var(--frame);border-radius:8px;background:var(--paper)}
:root[data-theme=dark] .fig .f-accent{filter:none}
"""


def esc(s) -> str:
    return html.escape(str(s if s is not None else ''), quote=True)


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def chapter_url(cid: str, anchor: str | None = None) -> str:
    return f'{BASE}/chapters/{cid}-{SLUGS[cid]}' + (f'#{anchor}' if anchor else '')


def num(cid: str) -> str:
    return str(int(cid))


class Book:
    def __init__(self, data: dict):
        self.d = data
        self.chapters = data['chapters']
        self.chapter = {c['id']: c for c in self.chapters}
        self.sources = {s['id']: s for s in data['sources']}
        self.columns = data['columns']
        self.labs = data['labs']
        self.lab = {l['id']: l for l in self.labs}
        self.prov = data['provenance']

    # ---------- 链接与出处 ----------
    def fix_links(self, h: str) -> str:
        cols = {c['id']: c for c in self.columns}

        def rep(m: re.Match) -> str:
            parts = m.group(1).split('/')
            if parts[0] == 'chapter':
                if parts[1] not in SLUGS:
                    raise SystemExit(f'未知章节链接 #{m.group(1)}')
                return f'href="{chapter_url(parts[1], parts[2] if len(parts) > 2 else None)}"'
            if parts[0] in cols:
                col = cols[parts[0]]
                page = parts[1] if len(parts) > 1 else col['pages'][0]['id']
                if page not in {p['id'] for p in col['pages']}:
                    raise SystemExit(f'未知专栏链接 #{m.group(1)}')
                return f'href="{BASE}/{col["id"]}/{page}' + (f'#{parts[2]}"' if len(parts) > 2 else '"')
            raise SystemExit(f'未知站内链接 #{m.group(1)}')
        h = re.sub(r'href="#([a-z]+(?:/[A-Za-z0-9-]+)*)"', rep, h)

        def ref(m: re.Match) -> str:
            s = self.sources.get(m.group(1))
            if not s:
                return m.group(0)
            return f'<a class="strata-ref" href="{BASE}/sources#{m.group(1).lower()}" title="{esc(s["title"])}">{m.group(1)}</a>'
        return re.sub(r'\[((?:S|R)\d{2})\]', ref, h)

    # ---------- 正文排版 ----------
    @staticmethod
    def anchor_headings(h: str) -> str:
        """给带 id 的 h2/h3 补上本站的 # 锚点（右侧大纲靠它取标题）。"""
        def rep(m: re.Match) -> str:
            n, attrs, inner = m.group(1), m.group(2), m.group(3)
            idm = re.search(r'\bid="([^"]+)"', attrs)
            if not idm:
                return m.group(0)
            label = esc(f'Permalink to “{strip_tags(inner)}”')
            return (f'<h{n}{attrs} tabindex="-1">{inner} '
                    f'<a class="header-anchor" href="#{idm.group(1)}" aria-label="{label}">&#8203;</a></h{n}>')
        return re.sub(r'<h([23])([^>]*)>([\s\S]*?)</h\1>', rep, h)

    @staticmethod
    def widgets(h: str) -> str:
        """<div class="viz" data-viz="名字">静态图</div>：静态图留在正文，下面接一块交互图（StrataBook.vue 按需加载）。"""
        def rep(m: re.Match) -> str:
            return f'{m.group(2)}{widget_box(viz=m.group(1))}'
        out, n = re.subn(r'<div class="viz" data-viz="([a-z0-9-]+)">([\s\S]*?</figure>)\s*</div>', rep, h)
        if h.count('data-viz=') != n:
            raise SystemExit('有交互图的结构和预期不同（应为 <div class="viz" data-viz><figure>…</figure></div>）')
        return out

    def body(self, h: str) -> str:
        return self.anchor_headings(wrap_tables(self.widgets(self.fix_links(h))))

    # ---------- 各类页面 ----------
    def chapter_page(self, c: dict) -> tuple[str, str]:
        cid = c['id']
        title = f'第 {num(cid)} 章 · {c["title"]}'
        lab = self.lab.get(c['lab']) if c.get('lab') else None
        courses = '、'.join(esc(x) for x in c['courses'])
        head = (
            f'<p class="strata-deck">{esc(c["deck"])}</p>'
            f'<p class="strata-meta">{esc(c["part"])} · {esc(c["level"])} · 关联课程：{courses}</p>'
            f'<div class="strata-goals"><p class="strata-label">学习后，你应能做到</p><ol>'
            + ''.join(f'<li>{esc(g)}</li>' for g in c['goals'])
            + f'</ol><p class="strata-prereq">先修建议：{esc(c["prereq"])}</p></div>'
        )
        tail = ''
        if lab:
            tail += (f'<div class="strata-card strata-lab-link"><p class="strata-label">本章实验</p>'
                     f'<p><a href="{BASE}/labs/{lab["id"]}"><strong>{esc(lab["title"])}</strong></a>：{esc(lab["description"])}</p></div>')
        srcs = ''.join(
            f'<li><a href="{BASE}/sources#{sid.lower()}"><code>{sid}</code> {esc(self.sources[sid]["title"])}</a>'
            f'<span class="strata-kind">{esc(self.sources[sid]["kind"])}</span></li>'
            for sid in c['sources'] if sid in self.sources)
        tail += (f'<div class="strata-card strata-sources"><p class="strata-label">本章源码与资料</p>'
                 f'<p class="strata-hint">链接固定到本版 SHA 的相关阅读窗口；接口事实不等于全路径运行验证。</p><ul>{srcs}</ul></div>')
        tail += quiz_html(c)
        md_body = head + self.body(c['html']) + tail
        return title, page(title, md_body, description=c['deck'], outline='[2, 2]')

    def column_page(self, col: dict, i: int) -> tuple[str, str]:
        p = col['pages'][i]
        u = col['upstream']
        related = '、'.join(
            f'<a href="{chapter_url(cid)}">第 {num(cid)} 章</a>' for cid in p['chapters'] if cid in self.chapter)
        pin = (f'本专栏讲的是 {esc(u["name"])}，不是 Strata。事实对照 {esc(u["name"])} 的固定提交 '
               f'<a href="{esc(u["url"])}/tree/{esc(u["commit"])}" target="_blank" rel="noopener noreferrer"><code>{esc(u["commit"][:12])}</code></a>'
               f'（提交于 {esc(u["commitDate"])}，核对于 {esc(u["date"])}）。')
        head = (f'<p class="strata-deck">{esc(p["deck"])}</p>'
                f'<p class="strata-meta">{esc(col["title"])} · 第 {i + 1} / {len(col["pages"])} 篇 · 对照本书：{related}</p>'
                f'<div class="strata-callout">{pin}</div>')
        tail = ''
        if i == 0:
            tail = (f'<h2 id="column-pages">{esc(col["title"])}</h2>'
                    + '<ol class="strata-list">' + ''.join(
                        f'<li><a href="{BASE}/{col["id"]}/{q["id"]}"><strong>{esc(q["title"])}</strong></a><br>{esc(q["deck"])}</li>'
                        for q in col['pages']) + '</ol>')
            tail = self.anchor_headings(tail)
        return p['title'], page(p['title'], head + self.body(p['html']) + tail, description=p['deck'], outline='[2, 2]')

    def lab_page(self, l: dict) -> str:
        e = l['experiment']
        chips = '、'.join(f'<a href="{chapter_url(cid)}">第 {num(cid)} 章 · {esc(short_title(self.chapter[cid]["title"]))}</a>'
                         for cid in l['chapters'])
        idx = self.labs.index(l) + 1
        letters = 'ABCDEFG'
        h = (f'<p class="strata-deck">{esc(l["description"])}</p>'
             f'<p class="strata-meta">实验 {idx:02d} · {esc(l["category"])} · 教学推演，非硬件实测 · 对应 {chips}</p>'
             f'<div class="strata-callout strata-warn"><strong>模型边界：</strong>{esc(l["assumptions"])}</div>'
             f'<h2 id="experiment">实验问题</h2>'
             f'<p><strong>{esc(e["question"])}</strong></p>'
             f'<p class="strata-label">先猜一猜</p><ol class="strata-choices">'
             + ''.join(f'<li><span class="strata-letter">{letters[j]}.</span> {esc(x)}</li>' for j, x in enumerate(e['choices']))
             + '</ol><p class="strata-label">动手验证</p><ol>'
             + ''.join(f'<li>{esc(s)}</li>' for s in e['steps']) + '</ol>'
             + widget_box(viz=e['widget'])
             + f'<details class="strata-answer"><summary>对答案</summary><p><strong>{letters[e["correct"]]}.</strong> {esc(e["answer"])}</p></details>'
             f'<h2 id="advanced">{esc(e.get("extra") or "进阶：完整参数")}</h2>'
             f'<p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p>'
             + widget_box(lab=l['id'])
             + f'<h2 id="task">本次实验任务</h2><p>{esc(l["task"])}</p>'
             f'<p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>')
        return page(l['title'], self.anchor_headings(h), description=l['description'], outline='[2, 2]')

    def labs_index(self) -> str:
        cats: dict[str, list] = {}
        for l in self.labs:
            cats.setdefault(l['category'], []).append(l)
        h = ('<p class="strata-deck">调一个变量，先预测，再观察，再解释。所有数字来自明确的教学模型；'
             '不会偷偷调用远程模型，也不会把模拟包装成显卡跑分。</p>')
        for cat, ls in cats.items():
            h += f'<h2 id="{slugify(cat)}">{esc(cat)}</h2><ul class="strata-list">'
            for l in ls:
                idx = self.labs.index(l) + 1
                chs = '、'.join(f'第 {num(c)} 章' for c in l['chapters'])
                h += (f'<li><a href="{BASE}/labs/{l["id"]}"><strong>实验 {idx:02d} · {esc(l["title"])}</strong></a>'
                      f'<br>{esc(l["description"])} <span class="strata-kind">{chs}</span></li>')
            h += '</ul>'
        h += ('<h2 id="code">继续走向真实代码</h2>'
              '<p>Python 标准库微型推理链：随机固定权重，完整走通输入、状态、MoE 与输出。不是 Strata 兼容实现，也不代表语言质量。</p>'
              '<ul class="strata-list">'
              f'<li><a href="{BASE}/files/tiny_inference.py" download>tiny_inference.py</a>：微型推理链</li>'
              f'<li><a href="{BASE}/files/test_tiny_inference.py" download>test_tiny_inference.py</a>：10 项测试</li>'
              f'<li><a href="{BASE}/files/README.md" target="_blank">README.md</a>：运行说明</li></ul>')
        return page('交互实验室', self.anchor_headings(h), description='《从 Strata 学推理系统》的 14 个交互实验。', outline='[2, 2]')

    def sources_page(self) -> str:
        p = self.prov
        walks = {w['source']: w for w in self.d['walkthroughs']}
        h = ('<p class="strata-deck">19 个项目阅读入口，6 项基础原理 / 平台资料，8 份重点逻辑导读。'
             '代码窗口、接口契约、历史注释与真实运行是不同证据层次。</p>'
             f'<div class="strata-callout"><strong>本版锚定的 Strata 提交：</strong><code>{esc(p["commit"])}</code><br>'
             f'提交于 {esc(p["commitDate"])}，本书版本 {esc(p["edition"])}（{esc(p["date"])}）。</div>'
             '<div class="strata-callout"><strong>建议的阅读方法：</strong>先看输入、输出、所有者与有效期；再区分当前可执行字段、'
             '接口承诺与历史说明；最后找能推翻错误解释的最小测试。不要把一个文件窗口推断为整个工程的覆盖率。</div>'
             '<h2 id="myths">四个常见误读</h2><ul class="strata-list">')
        for sid, t, text in MYTHS:
            h += f'<li><a href="#{sid.lower()}"><strong>{esc(t)}</strong></a>（{sid}）：{esc(text)}</li>'
        h += '</ul><h2 id="project">项目文件阅读窗口</h2>'
        for sid, s in self.sources.items():
            if sid.startswith('R'):
                continue
            h += self.source_block(s, walks.get(sid))
        h += '<h2 id="references">原始资料</h2>'
        for sid, s in self.sources.items():
            if sid.startswith('R'):
                h += self.source_block(s, None)
        h += ('<div class="strata-callout">文件窗口的行号用于定位阅读范围，长文件没有全部审阅。代码导读中的节选会省略空白与无关上下文，'
              '完整实现请查看不可变链接。项目注释可能保留旧阶段叙述，不能只凭一句注释判断当前所有路径。</div>')
        return page('源码地图', self.anchor_headings(h), description='《从 Strata 学推理系统》引用的 Strata 源码窗口、原始资料与重点逻辑导读。', outline='[2, 3]')

    def source_block(self, s: dict, w: dict | None) -> str:
        used = [c for c in self.chapters if s['id'] in c['sources'] or f'[{s["id"]}]' in c['html']]
        h = f'<h3 id="{s["id"].lower()}">{s["id"]} · {esc(s["title"])}</h3>'
        meta = f'<span class="strata-kind">{esc(s["kind"])}</span> '
        if s.get('path'):
            meta += f'<code>{esc(s["path"])}</code> 第 {s["start"]}–{s["end"]} 行 · '
        meta += f'<a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{"打开固定版本的代码" if s.get("path") else "打开资料"}</a>'
        h += f'<p class="strata-meta">{meta}</p><p>{esc(s["note"])}</p>'
        if s['id'] == 'S19':
            h += (f'<details class="strata-answer"><summary>Strata 的 MIT 许可全文</summary><pre><code>{esc(self.d["license"])}</code></pre></details>')
        if w:
            h += (f'<div class="strata-card"><p class="strata-label">逻辑导读 · {esc(w["title"])}</p>'
                  f'<pre class="strata-code"><code>{esc(w["code"])}</code></pre><ol>'
                  + ''.join(f'<li>{esc(x)}</li>' for x in w['steps'])
                  + f'</ol><p class="strata-callout strata-warn">{esc(w["challenge"])}</p></div>')
        if used:
            h += '<p class="strata-hint">出现在：' + '、'.join(
                f'<a href="{chapter_url(c["id"])}">第 {num(c["id"])} 章</a>' for c in used) + '</p>'
        return h

    def glossary_page(self) -> str:
        terms = sorted(self.d['terms'].items(), key=lambda kv: kv[1]['chapter'])
        h = f'<p class="strata-deck">先读一句能理解的解释，再回到出现这个概念的章节。全书共 {len(terms)} 个术语，按首次讲解的章节排列。</p>'
        cur = None
        for key, t in terms:
            if t['chapter'] != cur:
                if cur is not None:
                    h += '</dl>'
                cur = t['chapter']
                h += f'<h2 id="ch{cur}">第 {num(cur)} 章 · {esc(self.chapter[cur]["title"])}</h2><dl class="strata-terms">'
            en = f' <span class="strata-en">{esc(t["en"])}</span>' if t.get('en') and t['en'] != t['term'] else ''
            h += (f'<dt id="term-{esc(key)}">{esc(t["term"])}{en}</dt>'
                  f'<dd>{esc(t["meaning"])} <a href="{chapter_url(t["chapter"], t.get("anchor"))}">读原文 →</a></dd>')
        h += '</dl>'
        return page('术语表', self.anchor_headings(h), description='《从 Strata 学推理系统》术语表。', outline='[2, 2]')

    def teacher_page(self) -> str:
        rows = ''.join(f'<tr><td>{w["week"]}</td><td><strong>{esc(w["title"])}</strong><br>{esc(w["chapters"])}</td>'
                       f'<td>{esc(w["lab"])}</td><td>{esc(w["deliverable"])}</td></tr>' for w in self.d['weeks'])
        h = ('<p class="strata-deck">16 周、64 学时（每学时 45 分钟）、分层路线、形成性测验与课程项目。'
             '考核的是解释与证据，不是学生拥有什么显卡。</p>'
             '<h2 id="weeks">16 周安排</h2><p class="strata-hint">每周 2 理论 + 2 实验学时</p>'
             f'<div class="table-wrap"><table><thead><tr><th>周</th><th>章节 / 主题</th><th>实验</th><th>本周交付</th></tr></thead><tbody>{rows}</tbody></table></div>'
             '<p>配套下载：'
             f'<a href="{BASE}/files/benchmark_template.csv" download>基准记录模板（CSV）</a> · '
             f'<a href="{BASE}/files/benchmark_protocol.md" target="_blank">基准测试规程</a></p>')
        n = 0

        def add_id(m: re.Match) -> str:
            nonlocal n
            n += 1
            return f'<h2 id="guide-{n}">'
        teacher = wrap_tables(re.sub(r'<h2>', add_id, self.fix_links(self.d['teacher'])))
        return page('授课材料', self.anchor_headings(h + teacher), description='《从 Strata 学推理系统》的 16 周授课安排与教师手册。', outline='[2, 2]')

    def course_map_page(self) -> str:
        desc = self.d['courses']['descriptions']
        major = self.d['courses']['major']
        others = sorted({x for c in self.chapters for x in c['courses']} - set(major))
        h = ('<p class="strata-deck">同一段系统代码，往往同时涉及数学、状态与硬件。下面按课程列出对应的章节。</p>'
             '<p class="strata-hint">先修建议在每章开头；通识路线先用手算和浏览器模型建立直觉。</p>')
        for name in major + others:
            chs = [c for c in self.chapters if name in c['courses']]
            if not chs:
                continue
            h += f'<h2 id="{slugify(name)}">{esc(name)}</h2>'
            if desc.get(name):
                h += f'<p>{esc(desc[name])}</p>'
            h += '<ul class="strata-list">' + ''.join(
                f'<li><a href="{chapter_url(c["id"])}">第 {num(c["id"])} 章 · {esc(c["title"])}</a></li>' for c in chs) + '</ul>'
        return page('课程关联图', self.anchor_headings(h), description='《从 Strata 学推理系统》各章与大学课程的对应关系。', outline='[2, 2]')

    def index_page(self) -> str:
        p = self.prov
        parts: dict[str, list] = {}
        for c in self.chapters:
            parts.setdefault(c['part'], []).append(c)
        md = [
            '---', GENERATED, 'title: 从 Strata 学推理系统',
            'description: 以开源推理引擎 Strata 为案例的推理系统教材：一个 token 怎样在显卡、内存和硬盘之间被算出来，'
            '顺带串起计算机组成、操作系统、并行计算等基础课。28 章、两个专栏、14 个交互实验。',
            'pageClass: strata-book', 'prev: false', 'outline: [2, 2]', 'readerTools: false', '---', '',
            '# 从 Strata 学推理系统', '',
            f'{p["subtitle"]}。', '',
            '::: warning 初版 · AI 辅助编写 · 未经同行审阅',
            f'这是 [Jackwwg83]({p["authorUrl"]}) 用 AI 辅助编写的教材初版（v{p["edition"]}，{p["date"]}），没有经过正式的同行外审。'
            f'发现错误请到[上游仓库提交勘误]({p["issues"]})。它也不是 Strata 官方作品，不代表上游作者背书。',
            ':::', '',
            '你用过 ChatGPT，也许还在自己电脑上跑过本地模型。这本书拆开一个真实的开源推理引擎 '
            f'[Strata](https://github.com/{p["repo"]})，带你看清一个 token 是怎样在显卡、内存和硬盘之间被算出来的，'
            '顺便把计算机组成、操作系统、算法这些基础知识串起来。每章都有能上手玩的交互图。', '',
            '本站转载时换成了本站的排版，并接入站内搜索和[阅读工具](/notes)（书签、划词高亮、每章笔记）；'
            '交互图沿用原书的教学代码，自测题写成“题目 + 折叠答案”。无需显卡即可学习与实验。', '',
            f'<a class="reading-link" href="{chapter_url("01")}">从第 1 章开始阅读 <span aria-hidden="true">→</span></a>', '',
            '## 学习路线 {#tracks}', '',
            '同一本教材，三种深度；路线只决定先读哪些章，不删除内容。', '',
        ]
        for t in self.d['tracks']:
            links = ' · '.join(f'[{num(cid)}]({chapter_url(cid)})' for cid in t['chapters'])
            md += [f'**{t["name"]}**（{t["sub"]}）：{t["desc"]}', '', f'章节：{links}', '']
        md += ['## 目录 {#toc}', '']
        for part, chs in parts.items():
            md += [f'### {part}', '']
            for c in chs:
                md.append(f'- [第 {num(c["id"])} 章 · {c["title"]}]({chapter_url(c["id"])})：{c["deck"]}')
            md.append('')
        md += ['## 专栏 {#columns}', '']
        for col in self.columns:
            md += [f'### {col["title"]}', '', col['deck'], '']
            for q in col['pages']:
                md.append(f'- [{q["title"]}]({BASE}/{col["id"]}/{q["id"]})')
            md.append('')
        md += [
            '## 实验与资料 {#resources}', '',
            f'- [交互实验室]({BASE}/labs/)：14 个“先猜、再调参数、再解释”的实验，外加一条 Python 标准库写的微型推理链。',
            f'- [源码地图]({BASE}/sources)：书中每个 S/R 编号对应的 Strata 源码窗口、原始资料和逻辑导读。',
            f'- [术语表]({BASE}/glossary)：正文里带下划线的术语，鼠标停留（手机上点一下）也会浮出解释。',
            f'- [课程关联图]({BASE}/course-map)：各章对应的大学课程。',
            f'- [授课材料]({BASE}/teacher)：16 周、64 学时的课程安排和教师手册。', '',
            '## 版本与范围 {#scope}', '',
            f'- 本书版本：v{p["edition"]}（{p["date"]}），对照 Strata 提交 '
            f'[`{p["commit"][:12]}`](https://github.com/{p["repo"]}/tree/{p["commit"]})。',
            f'- 审阅范围：{p["scope"]}',
            f'- 关于数字：{p["measurements"]}',
            f'- 读者：{p["audience"]}', '',
            '## 来源与许可 {#license}', '',
            f'- 原书：[从 Strata 学推理系统]({UPSTREAM})，作者 [Jackwwg83]({p["authorUrl"]})（AI 辅助编写），在线版 <https://strata-inference-textbook.vercel.app>',
            '- 许可：正文与课程内容 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans)；'
            '交互图与实验的教学代码 MIT；摘编的 Strata 源码保留上游 MIT。本站的转载页同样按 CC BY-SA 4.0 共享。',
            f'- 本站的改动：换成本站排版并按页拆分；站内链接改成本站地址；自测题改为折叠答案；'
            f'章节笔记、书签改用本站阅读工具；未改动正文文字。',
            f'- <a href="{BASE}/LICENSE-CONTENT.txt" target="_blank">内容许可</a> · '
            f'<a href="{BASE}/LICENSE.txt" target="_blank">教学代码许可</a> · '
            f'<a href="{BASE}/Strata-MIT.txt" target="_blank">Strata 源码许可</a> · '
            f'<a href="{BASE}/NOTICE.txt" target="_blank">本站的转载方式</a>', '',
        ]
        return '\n'.join(md)

    def sidebar(self) -> list:
        sb = [{'text': '从 Strata 学推理系统', 'items': [
            {'text': '返回知识库', 'link': '/'},
            {'text': '封面与目录', 'link': f'{BASE}/'},
        ]}]
        parts: dict[str, list] = {}
        for c in self.chapters:
            parts.setdefault(c['part'], []).append(c)
        for i, (part, chs) in enumerate(parts.items()):
            sb.append({'text': part, 'collapsed': i > 0, 'items': [
                {'text': f'第 {num(c["id"])} 章 · {c["title"]}', 'link': chapter_url(c['id'])} for c in chs]})
        for col in self.columns:
            sb.append({'text': f'专栏 · {col["nav"]}', 'collapsed': True, 'items': [
                {'text': q['title'], 'link': f'{BASE}/{col["id"]}/{q["id"]}'} for q in col['pages']]})
        sb.append({'text': '实验与资料', 'collapsed': False, 'items': [
            {'text': '交互实验室', 'link': f'{BASE}/labs/'},
            {'text': '源码地图', 'link': f'{BASE}/sources'},
            {'text': '术语表', 'link': f'{BASE}/glossary'},
            {'text': '课程关联图', 'link': f'{BASE}/course-map'},
            {'text': '授课材料', 'link': f'{BASE}/teacher'},
        ]})
        return sb


MYTHS = [
    ('S04', '48 层，不是 48 个 GDN 层', '当前几何为 36 GDN + 12 QSA；旧注释不应覆盖可执行定义。'),
    ('S18', '805,306,368 B = 768 MiB', '单位逐项验算，不把十进制 MB 与二进制 MiB 混用。'),
    ('S11', '八路轮换，不是 LRU', '判断替换算法要看实际状态更新，不凭缓存名称猜测。'),
    ('S07', '精确匹配，不照搬 p/q 公式', '经典投机采样和当前接口分开讲，状态与随机历史也需一致。'),
]


def wrap_tables(h: str) -> str:
    """表格放进可横向滚动的 .table-wrap；原书已经包好的不再重复包。"""
    out, pos, wrapped = [], 0, False
    for m in re.finditer(r'<table\b[^>]*>|</table>', h):
        out.append(h[pos:m.start()])
        if m.group(0) == '</table>':
            out.append('</table>' if wrapped else '</table></div>')
        else:
            wrapped = bool(re.search(r'<div class="table-wrap">\s*$', h[:m.start()]))
            out.append(m.group(0) if wrapped else f'<div class="table-wrap">{m.group(0)}')
        pos = m.end()
    out.append(h[pos:])
    return ''.join(out)


def short_title(t: str) -> str:
    return re.split(r'[：:]', t)[0]


def slugify(s: str) -> str:
    return 'c-' + ''.join(f'{ord(ch):x}' if not ch.isascii() else ch for ch in s if ch.isalnum())[:40]


def widget_box(viz: str | None = None, lab: str | None = None) -> str:
    attr = f'data-viz="{viz}"' if viz else f'data-lab="{lab}"'
    return (f'<div class="strata-widget reader-ignore" {attr}>'
            '<p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div>')


def quiz_html(c: dict) -> str:
    letters = 'ABCDEFG'
    h = ('<h2 id="quiz">检查理解</h2>'
         '<p class="strata-hint">3 道自测公开附解析，适合学习反馈，不作为保密考试。先自己选，再展开答案。</p>')
    for i, q in enumerate(c['quiz']):
        h += (f'<div class="strata-quiz"><p><strong>{i + 1}. {esc(q["text"])}</strong></p><ol class="strata-choices">'
              + ''.join(f'<li><span class="strata-letter">{letters[j]}.</span> {esc(x)}</li>' for j, x in enumerate(q['choices']))
              + f'</ol><details class="strata-answer"><summary>参考答案</summary><p><strong>{letters[q["correct"]]}.</strong> {esc(q["why"])}</p></details></div>')
    h += (f'<h2 id="open-problem">开放题 · 把条件说完整</h2><p>{esc(c["problem"])}</p>'
          f'<details class="strata-answer"><summary>参考论证与评分要点</summary><p>{esc(c["answer"])}</p></details>')
    return Book.anchor_headings(h)


def flatten(content: str) -> str:
    # Markdown 里的 HTML 块遇到空行就结束：<pre> 里的换行写成字符引用，其余空行去掉
    content = re.sub(r'<pre\b[\s\S]*?</pre>', lambda m: m.group(0).replace('\n', '&#10;'), content)
    content = re.sub(r'\n\s*\n', '\n', content)
    return content.strip()


def page(title: str, body_html: str, description: str = '', outline: str = '[2, 2]') -> str:
    fm = [
        '---', GENERATED, f'title: {json.dumps(title, ensure_ascii=False)}',
    ]
    if description:
        fm.append(f'description: {json.dumps(description, ensure_ascii=False)}')
    fm += ['pageClass: strata-book', f'outline: {outline}', '---', '']
    return '\n'.join(fm) + f'\n# {title}\n\n<div class="strata-body" v-pre>\n{flatten(body_html)}\n</div>\n'


def copy_widgets(repo: Path) -> dict[str, str]:
    """交互图的教学代码复制到 public，并生成挂载页 widget.html。返回 交互图名 → 文件名。"""
    wdir = PUB / 'widget'
    if wdir.exists():
        shutil.rmtree(wdir)
    (wdir / 'viz').mkdir(parents=True)
    src = repo / 'src'
    for n in ['style.css', 'machine.css', 'lab-math.js', 'labs.js']:
        shutil.copy(src / n, wdir / n)
    shutil.copy(src / 'viz' / 'core.js', wdir / 'core.js')
    math = sorted(p for p in (src / 'viz').glob('*.math.js'))
    (wdir / 'math.js').write_text(
        '/* 由 scripts/import-strata-textbook.py 合并：上游 src/viz/*.math.js（MIT） */\n'
        + '\n'.join(p.read_text(encoding='utf-8') for p in math), encoding='utf-8')
    names: dict[str, str] = {}
    for p in sorted((src / 'viz').glob('*.js')):
        if p.name == 'core.js' or p.name.endswith('.math.js'):
            continue
        shutil.copy(p, wdir / 'viz' / p.name)
        for n in re.findall(r"Viz\.register\('([a-z0-9-]+)'", p.read_text(encoding='utf-8')):
            names[n] = p.stem
    (wdir / 'site.css').write_text(WIDGET_CSS, encoding='utf-8')
    (wdir / 'widget.html').write_text(WIDGET_HTML.replace('__NAMES__', json.dumps(names, separators=(',', ':'))), encoding='utf-8')
    return names


WIDGET_HTML = """<!doctype html>
<!-- 由 scripts/import-strata-textbook.py 生成：单独挂载《从 Strata 学推理系统》的一个交互图或实验面板。
     用法：widget.html?viz=<交互图名> 或 widget.html?lab=<实验名>，加 &theme=dark 用深色。
     交互图代码来自上游 src/（MIT），见 ../LICENSE.txt。 -->
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><link rel="icon" href="data:,">
<title>交互图</title>
<script>
var Q = new URLSearchParams(location.search);
if (Q.get('theme') === 'dark') document.documentElement.setAttribute('data-theme', 'dark');
</script>
<link rel="stylesheet" href="style.css"><link rel="stylesheet" href="machine.css"><link rel="stylesheet" href="site.css">
</head><body><div id="strata-widget"></div>
<script src="lab-math.js"></script><script src="core.js"></script><script src="math.js"></script>
<script>
(function () {
  var NAMES = __NAMES__;
  var box = document.getElementById('strata-widget');
  function report() { parent.postMessage({ strataWidget: true, h: Math.ceil(box.getBoundingClientRect().height) + 2 }, '*'); }
  function load(src, done) { var s = document.createElement('script'); s.src = src; s.onload = done; s.onerror = function () { box.textContent = '交互图加载失败。'; report(); }; document.body.appendChild(s); }
  var viz = Q.get('viz'), lab = Q.get('lab');
  function mount() {
    if (viz) { box.innerHTML = '<div class="viz" data-viz="' + viz.replace(/[^a-z0-9-]/g, '') + '"></div>'; Viz.mountAll(box); }
    else if (lab) { var el = document.createElement('div'); box.appendChild(el); LabViews.mount(lab.replace(/[^a-z0-9-]/g, ''), el); }
    if (window.ResizeObserver) new ResizeObserver(report).observe(box);
    report();
  }
  if (viz && NAMES[viz]) load('viz/' + NAMES[viz] + '.js', mount);
  else if (lab) load('labs.js', mount);
  else { box.textContent = '没有这个交互图。'; report(); }
})();
</script>
</body></html>
"""

NOTICE = f"""本站转载的《从 Strata 学推理系统》

原书：从 Strata 学推理系统 · Jackwwg83 · AI 辅助编写
仓库：{UPSTREAM}
本站导入的提交：{UPSTREAM_COMMIT}

许可
- 正文与课程内容（content/）：CC BY-SA 4.0，见 LICENSE-CONTENT.txt。
  本站的转载页（docs/strata-inference/）同样按 CC BY-SA 4.0 共享。
- 交互图与实验的教学代码（src/、labs/）：MIT，见 LICENSE.txt。
- 书中摘编的 Strata 源码：上游 MIT，见 Strata-MIT.txt。
- 原书不是 Strata 官方作品，不代表上游作者背书。

本站做的修改
- 用 scripts/import-strata-textbook.py 把上游构建出的整本书数据转换成本站的 VitePress 页面：
  28 章、两个专栏 10 篇、14 个实验、源码地图、术语表、课程关联图、授课材料各成一页；
- 换成本站的排版与配色；站内链接改成本站地址；
- 每章的自测题和开放题改成“题目 + 折叠答案”，原书的进度、书签、笔记功能改用本站的阅读工具；
- 交互图沿用上游教学代码，放在独立页面 widget.html 里嵌入，配色换成本站的；
- 未翻译、未删改正文文字；原书的匿名访问统计、多语言版本和更新日志未转载。
"""


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    repo = Path(sys.argv[1]).resolve()
    subprocess.run(['node', 'scripts/build.cjs'], cwd=repo, check=True, stdout=subprocess.DEVNULL)
    app = (repo / 'dist' / 'index.html').read_text(encoding='utf-8')
    m = re.search(r'<script id="book-data" type="application/json">([\s\S]*?)</script>', app)
    book = Book(json.loads(m.group(1)))
    if set(SLUGS) != set(book.chapter):
        raise SystemExit(f'章节编号和 SLUGS 不一致：{sorted(set(book.chapter) ^ set(SLUGS))}')

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / 'chapters').mkdir(parents=True)
    for c in book.chapters:
        _, md = book.chapter_page(c)
        (OUT / 'chapters' / f'{c["id"]}-{SLUGS[c["id"]]}.md').write_text(md, encoding='utf-8')
    for col in book.columns:
        (OUT / col['id']).mkdir()
        for i, p in enumerate(col['pages']):
            _, md = book.column_page(col, i)
            (OUT / col['id'] / f'{p["id"]}.md').write_text(md, encoding='utf-8')
    (OUT / 'labs').mkdir()
    (OUT / 'labs' / 'index.md').write_text(book.labs_index(), encoding='utf-8')
    for l in book.labs:
        (OUT / 'labs' / f'{l["id"]}.md').write_text(book.lab_page(l), encoding='utf-8')
    (OUT / 'sources.md').write_text(book.sources_page(), encoding='utf-8')
    (OUT / 'glossary.md').write_text(book.glossary_page(), encoding='utf-8')
    (OUT / 'teacher.md').write_text(book.teacher_page(), encoding='utf-8')
    (OUT / 'course-map.md').write_text(book.course_map_page(), encoding='utf-8')
    (OUT / 'index.md').write_text(book.index_page(), encoding='utf-8')
    SIDEBAR.write_text(json.dumps(book.sidebar(), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    PUB.mkdir(parents=True, exist_ok=True)
    names = copy_widgets(repo)
    used = set(re.findall(r'data-viz="([a-z0-9-]+)"', ''.join(f.read_text(encoding='utf-8') for f in OUT.rglob('*.md'))))
    if used - set(names):
        raise SystemExit(f'正文用到了没有注册的交互图：{sorted(used - set(names))}')
    terms = {k: {**t, 'url': chapter_url(t['chapter'], t.get('anchor')), 'chapterTitle': book.chapter[t['chapter']]['title']}
             for k, t in book.d['terms'].items()}
    (PUB / 'terms.json').write_text(json.dumps(terms, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    files = PUB / 'files'
    files.mkdir(exist_ok=True)
    for n in ['tiny_inference.py', 'test_tiny_inference.py', 'README.md', 'benchmark_template.csv', 'benchmark_protocol.md']:
        shutil.copy(repo / 'labs' / n, files / n)
    shutil.copy(repo / 'LICENSE', PUB / 'LICENSE.txt')
    shutil.copy(repo / 'LICENSE-CONTENT.md', PUB / 'LICENSE-CONTENT.txt')
    shutil.copy(repo / 'licenses' / 'Strata-MIT.txt', PUB / 'Strata-MIT.txt')
    (PUB / 'NOTICE.txt').write_text(NOTICE, encoding='utf-8')

    n_pages = len(list(OUT.rglob('*.md')))
    print(f'写入 {n_pages} 页（{len(book.chapters)} 章、{sum(len(c["pages"]) for c in book.columns)} 篇专栏、'
          f'{len(book.labs)} 个实验）；交互图 {len(used)} 个已用 / {len(names)} 个已注册；术语 {len(terms)} 个')


if __name__ == '__main__':
    main()
