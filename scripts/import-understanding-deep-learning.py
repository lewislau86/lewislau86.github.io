#!/usr/bin/env python3
"""把《理解深度学习》中文译本的上游 Markdown 书稿导入为本站的原生 VitePress 页面。

上游：https://github.com/happydog-intj/understanding-deep-learning-zh
用法：
    git clone https://github.com/happydog-intj/understanding-deep-learning-zh /tmp/udl
    git -C /tmp/udl checkout 81eb86391a04431314223d162b0ec386dcf0a5da
    python3 scripts/import-understanding-deep-learning.py /tmp/udl

只做发布所需的技术性改动，不改译文（译本许可为 CC BY-NC-ND 4.0）：
- 每页加 frontmatter（pageClass，供阅读样式和来源说明使用）；
- 图片路径从上游站点根目录 /figures/ 改为本站的 /understanding-deep-learning/book/figures/；
- 上游首页（hero 布局）换成跳转到本站的全书目录页。
插图本身在 docs/public/understanding-deep-learning/book/figures/，与上游 docs/public/figures/ 相同。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'understanding-deep-learning' / 'book'
BASE = '/understanding-deep-learning/book'
UPSTREAM_COMMIT = '81eb86391a04431314223d162b0ec386dcf0a5da'

PAGES = [
    'preface.md',
    'acknowledgements.md',
    *[f'chapters/{n}' for n in (
        '01-introduction.md', '02-supervised-learning.md', '03-shallow-neural-networks.md',
        '04-deep-neural-networks.md', '05-loss-functions.md', '06-fitting-models.md',
        '07-gradients-and-initialization.md', '08-measuring-performance.md', '09-regularization.md',
        '10-convolutional-networks.md', '11-residual-networks.md', '12-transformers.md',
        '13-graph-neural-networks.md', '14-unsupervised-learning.md', '15-generative-adversarial-networks.md',
        '16-normalizing-flows.md', '17-variational-autoencoders.md', '18-diffusion-models.md',
        '19-reinforcement-learning.md', '20-why-does-deep-learning-work.md', '21-deep-learning-and-ethics.md',
    )],
    'appendices/a-notation.md',
    'appendices/b-mathematics.md',
    'appendices/c-probability.md',
]

HEADER = f"""---
# 由 scripts/import-understanding-deep-learning.py 从上游译本（{UPSTREAM_COMMIT[:7]}）生成，请勿手改正文
pageClass: udl-book
---

"""

INDEX = """---
title: 理解深度学习
# 旧地址 /understanding-deep-learning/book/ 是上游站点的首页，现在跳到本站的全书目录
pageClass: udl-book
readerTools: false
---

<script setup>
import { onMounted } from 'vue'
onMounted(() => location.replace('/understanding-deep-learning/'))
</script>

# 理解深度学习

正在前往[全书目录](/understanding-deep-learning/)……
"""


def convert(text: str) -> str:
    if text.startswith('---\n'):
        raise SystemExit('上游页面出现了 frontmatter，需要先合并处理')
    text = text.replace('](/figures/', f']({BASE}/figures/')
    text = text.replace('src="/figures/', f'src="{BASE}/figures/')
    if '](/' in text.replace(f']({BASE}/', ''):
        raise SystemExit('出现了新的站内绝对链接，需要补充路径改写规则')
    return HEADER + text


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    src = Path(sys.argv[1]) / 'docs'
    for rel in PAGES:
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(convert((src / rel).read_text(encoding='utf-8')), encoding='utf-8')
    (OUT / 'index.md').write_text(INDEX, encoding='utf-8')
    missing = sorted(
        p for p in (src / 'public' / 'figures').rglob('*') if p.is_file()
        and not (ROOT / 'docs/public/understanding-deep-learning/book/figures' / p.relative_to(src / 'public' / 'figures')).exists()
    ) if (src / 'public' / 'figures').exists() else []
    print(f'写入 {len(PAGES) + 1} 页到 {OUT.relative_to(ROOT)}')
    if missing:
        print(f'注意：{len(missing)} 张上游插图不在本站 public 目录里，例如 {missing[0]}')


if __name__ == '__main__':
    main()
