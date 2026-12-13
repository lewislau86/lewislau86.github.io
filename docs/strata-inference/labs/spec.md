---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "草稿值得猜多长"
description: "比较 k=0…5 的预期 token、时间和净收益。"
pageClass: strata-book
outline: [2, 2]
---

# 草稿值得猜多长

<div class="strata-body" v-pre>
<p class="strata-deck">比较 k=0…5 的预期 token、时间和净收益。</p><p class="strata-meta">实验 11 · 投机与复用 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/19-draft-length">第 19 章 · 草稿该猜几个</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>同位置条件接受率 p；成本为线性教学式，不是上游完整 CostModel。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>草稿的接受率 p 从 0.86 降到 0.5，最划算的草稿个数会怎样？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 不变：接受率只影响猜对几个</li><li><span class="strata-letter">B.</span> 变多：多猜几个，总能多中几个</li><li><span class="strata-letter">C.</span> 变少：后面的草稿几乎白猜</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>保持另两个滑块不动，读右边「Strata 的规则会选」和「速度」。</li><li>把「接受率 p」从 0.86 拖到 0.50，再读这两项。</li><li>再把「接受率 p」拖到 0.40，看「Strata 的规则会选」。</li></ol><div class="strata-widget reader-ignore" data-viz="draft-window"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>C.</strong> 变少。p = 0.86 时选 k = 3，速度 72.8 token/s，是不猜的 1.49 倍；p = 0.50 时选 k = 1，速度 54.0 token/s；p = 0.40 时选 k = 0，不猜，48.8 token/s，因为 k = 1 只比不猜快不到 5%。第 k 个草稿平均只多带来 p^k 个 token，窗口却越宽越贵。第 19 章 19.3 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：线性成本模型下 k = 0…5 的收益表 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：线性成本模型下 k = 0…5 的收益表”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="spec"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>设置 p=0/1，再增大草稿成本，确认能退回无草稿。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
