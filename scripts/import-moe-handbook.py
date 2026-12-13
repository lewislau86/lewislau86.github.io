#!/usr/bin/env python3
"""把《终极 MoE 训练手册》中文译本导入为本站的原生 VitePress 页面。

上游：https://github.com/leonyuhe/moe-handbook-zh （CC BY 4.0）
输入是上游构建好的单页 docs/index.html（正文已渲染：代码高亮、引用编号都已解析）：
    curl -L -o /tmp/moe-index.html \\
      https://raw.githubusercontent.com/leonyuhe/moe-handbook-zh/f4ce1efe9501478ceef5e7c9811dd1208bbaca8a/docs/index.html
    python3 scripts/import-moe-handbook.py /tmp/moe-index.html

做的事情：
- 按章拆成多页（第 3 章按 3.0～3.7 再拆），写到 docs/moe-handbook-zh/；
- 每页的首个标题变成 Markdown 一级标题，其余标题依次升级，并补上本站的 # 锚点；
- 跨页的 #锚点 改写成 /moe-handbook-zh/<页>#锚点，脚注链接指向参考文献页；
- 正文里的内联 <script>/<style> 去掉：示意图预先渲染成 SVG，样式移到 theme/moe/moe-book.css，
  交互（交互图懒加载、脚注浮窗、复制代码）由 theme/moe/MoeHandbook.vue 实现；
- 脚注浮窗的数据写到 docs/public/moe-handbook-zh/fn-data.json，锚点到页面的映射写到
  docs/.vitepress/theme/moe/anchors.json（旧的单页地址 /moe-handbook-zh/#锚点 靠它跳到新页面）。
不改动译文文字。
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'moe-handbook-zh'
BASE = '/moe-handbook-zh'
UPSTREAM_COMMIT = 'f4ce1efe9501478ceef5e7c9811dd1208bbaca8a'

# (页面文件名, 本页从哪个标题 id 开始)；下一页的起点就是本页的终点
PAGES = [
    ('1-introduction', 's-1'),
    ('2-setup-and-first-run', 's-2'),
    ('3-anatomy-of-moe-training', 's-3'),
    ('3-1-router-scoring', 's-3-1'),
    ('3-2-routing-strategy', 's-3-2'),
    ('3-3-load-balancing', 's-3-3'),
    ('3-4-experts', 's-3-4'),
    ('3-5-block-layout', 's-3-5'),
    ('3-6-training-and-stability', 's-3-6'),
    ('3-7-systems', 's-3-7'),
    ('4-from-training-to-serving', 's-4'),
    ('5-conclusion', 's-5'),
    ('appendix', 's-a'),
    ('references', 'references'),
]

GENERATED = f'# 由 scripts/import-moe-handbook.py 从上游译本（{UPSTREAM_COMMIT[:7]}）生成，请勿手改正文'


def megatron_svg() -> str:
    """上游用内联脚本画的“Megatron 索引 token 文件”示意图，这里照同样的逻辑预先画好。"""
    ids = [17, 42, 128001, 9, 81, 6, 128001]
    cells = ''.join(
        f'<rect class="{"a" if i < 3 else "b"}" x="{112 + i * 68}" y="48" width="64" height="40" rx="3"/>'
        f'<text class="token" x="{112 + i * 68 + 32}" y="73">{v}</text>'
        for i, v in enumerate(ids)
    )
    return (
        '<svg viewBox="0 0 600 224" role="img" aria-labelledby="megatron-tokenization-format-title megatron-tokenization-format-desc">'
        '<title id="megatron-tokenization-format-title">Megatron\'s indexed token files</title>'
        '<desc id="megatron-tokenization-format-desc">Two documents share one binary token file. Document zero has three int32 tokens and starts at byte zero; document one has four tokens and starts at byte twelve. The index records those lengths and byte offsets. Each document ends with token 128001.</desc>'
        '<defs><marker id="megatron-tokenization-format-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path class="arrowhead" d="M 0 0 L 10 5 L 0 10 Z"/></marker></defs>'
        '<text class="label" x="8" y="72">.bin</text>'
        '<text class="document" x="212" y="28">Document 0</text>'
        '<text class="document" x="450" y="28">Document 1</text>'
        f'{cells}'
        '<path class="link" d="M 144 152 L 144 94" marker-end="url(#megatron-tokenization-format-arrow)"/>'
        '<path class="link" d="M 348 152 L 348 94" marker-end="url(#megatron-tokenization-format-arrow)"/>'
        '<text class="label" x="8" y="181">.idx</text>'
        '<rect class="index" x="112" y="156" width="200" height="60" rx="3"/>'
        '<rect class="index" x="320" y="156" width="268" height="60" rx="3"/>'
        '<text x="212" y="180">Offset: 0 bytes</text><text x="212" y="200">Length: 3 tokens</text>'
        '<text x="454" y="180">Offset: 12 bytes</text><text x="454" y="200">Length: 4 tokens</text>'
        '</svg>'
    )


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    src = Path(sys.argv[1]).read_text(encoding='utf-8')
    main_html = src[src.index('<main'):src.index('</main>')]
    main_html = main_html[main_html.index('>') + 1:]

    # 脚注浮窗数据
    m = re.search(r'<script type="application/json" id="fn-data">([\s\S]*?)</script>', main_html)
    fn_data = json.loads(m.group(1))
    body = main_html[:m.start()]

    # 去掉内联脚本与样式；示意图换成预先画好的 SVG
    if body.count('class="megatron-tokenization-format"') != 1:
        raise SystemExit('Megatron 示意图的结构变了，需要更新 megatron_svg()')
    body = body.replace('<div class="megatron-tokenization-format"></div>',
                        f'<div class="megatron-tokenization-format">{megatron_svg()}</div>')
    body = re.sub(r'<script\b[\s\S]*?</script>', '', body)
    body = re.sub(r'<style\b[\s\S]*?</style>', '', body)
    body = re.sub(r'<!--[\s\S]*?-->', '', body)
    # 交互图：<noscript> 里的静态海报直接显示，脚本加载交互版后再隐藏
    body = re.sub(r'<noscript>\s*<img ([^>]*?)>\s*</noscript>', r'<img class="viz-poster" loading="lazy" \1>', body)
    body = body.replace('<section id="references">', '<div id="references">', 1)
    body = re.sub(r'</section>\s*$', '</div>', body.rstrip())

    # 切页
    starts = []
    for slug, hid in PAGES:
        pat = r'<div id="references">' if hid == 'references' else rf'<h[2-5][^>]*\bid="{re.escape(hid)}"'
        mm = re.search(pat, body)
        if not mm:
            raise SystemExit(f'找不到 {hid}')
        starts.append(mm.start())
    if starts != sorted(starts):
        raise SystemExit('PAGES 的顺序和正文不一致')
    chunks = [body[a:b] for a, b in zip(starts, starts[1:] + [len(body)])]

    pages = []
    anchors: dict[str, str] = {}
    for (slug, hid), chunk in zip(PAGES, chunks):
        if hid == 'references':
            title, level = '参考文献', 2
            content = chunk
        else:
            hm = re.match(rf'<h([2-5])[^>]*\bid="{re.escape(hid)}"[^>]*>([\s\S]*?)</h\1>', chunk)
            level, title = int(hm.group(1)), strip_tags(hm.group(2))
            content = chunk[hm.end():]
        anchors[hid] = slug
        for i in re.findall(r'\bid="([^"]+)"', content):
            anchors.setdefault(i, slug)
        pages.append((slug, hid, title, level, content))

    def fix_links(content: str, slug: str) -> str:
        def rep(mm: re.Match) -> str:
            target = mm.group(1)
            page = anchors.get(target)
            if target.startswith('ref-'):
                page = 'references'
            if page is None:
                raise SystemExit(f'找不到锚点 #{target}')
            if page == slug:
                return f'href="#{target}"'
            if dict((p[1], p[0]) for p in pages).get(target) == page:   # 指向某页的开头
                return f'href="{BASE}/{page}"'
            return f'href="{BASE}/{page}#{target}"'
        content = re.sub(r'href="#([^"]+)"', rep, content)
        # 脚注上标点击时弹出出处浮窗（MoeHandbook.vue）；带 target 属性后 VitePress 路由不接管这类链接，
        # 浮窗脚本才能拦下点击。没有脚本时仍是普通链接，跳到参考文献。
        return content.replace(' data-footnote-ref=""', ' data-footnote-ref="" target="_self"')

    def shift_headings(content: str, level: int) -> str:
        delta = level - 1

        def rep(mm: re.Match) -> str:
            n, attrs, inner = int(mm.group(1)), mm.group(2), mm.group(3)
            new = max(2, n - delta)
            idm = re.search(r'\bid="([^"]+)"', attrs)
            anchor = ''
            if idm:
                label = html.escape(f'Permalink to “{strip_tags(inner)}”', quote=True)
                anchor = f' <a class="header-anchor" href="#{idm.group(1)}" aria-label="{label}">&#8203;</a>'
                attrs = attrs + ' tabindex="-1"'
            return f'<h{new}{attrs}>{inner}{anchor}</h{new}>'
        return re.sub(r'<h([2-6])([^>]*)>([\s\S]*?)</h\1>', rep, content)

    def flatten(content: str) -> str:
        # Markdown 里的 HTML 块遇到空行就结束：<pre> 里的换行写成字符引用，其余空行去掉
        content = re.sub(r'<pre\b[\s\S]*?</pre>', lambda mm: mm.group(0).replace('\n', '&#10;'), content)
        content = re.sub(r'\n\s*\n', '\n', content)
        return content.strip()

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob('*.md'):
        if f.name != 'index.md':
            f.unlink()
    for slug, hid, title, level, content in pages:
        content = flatten(shift_headings(fix_links(content, slug), level))
        md = (
            f'---\n{GENERATED}\ntitle: {json.dumps(title, ensure_ascii=False)}\n'
            f'pageClass: moe-book\noutline: [2, 3]\n---\n\n'
            f'# {title} {{#{hid}}}\n\n'
            f'<div class="moe-body" v-pre>\n{content}\n</div>\n'
        )
        (OUT / f'{slug}.md').write_text(md, encoding='utf-8')

    (ROOT / 'docs/public/moe-handbook-zh/fn-data.json').write_text(
        json.dumps(fn_data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    theme_dir = ROOT / 'docs/.vitepress/theme/moe'
    theme_dir.mkdir(parents=True, exist_ok=True)
    (theme_dir / 'anchors.json').write_text(json.dumps(anchors, ensure_ascii=False, indent=0), encoding='utf-8')
    toc = [(slug, title, level) for slug, _, title, level, _ in pages]
    (theme_dir / 'pages.json').write_text(json.dumps(toc, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'写入 {len(pages)} 页；锚点 {len(anchors)} 个；脚注 {len(fn_data)} 条')
    for slug, title, level in toc:
        print(f'  {slug:32s} {title}')


if __name__ == '__main__':
    main()
