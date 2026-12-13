---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "从 logits 到概率"
description: "调温度与随机数，观察分布和取样的区别。"
pageClass: strata-book
outline: [2, 2]
---

# 从 logits 到概率

<div class="strata-body" v-pre>
<p class="strata-deck">调温度与随机数，观察分布和取样的区别。</p><p class="strata-meta">实验 02 · 概率与数值 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/02-tokens-and-sampling">第 2 章 · 词元、条件概率与采样</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>只使用三个分数，不模拟完整 top-k/top-p/惩罚链。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>把温度从 1 调到 2，概率最高的“猫”会怎样？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 被别的词超过，不再排第一</li><li><span class="strata-letter">B.</span> 概率变低，但仍排第一</li><li><span class="strata-letter">C.</span> 不变：温度只影响掷骰子</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>拖动「温度 T」，从 1.0 拖到 2.0，盯住右边「“猫”的概率」，再看左边五根概率条的顺序。</li><li>再把「温度 T」拖到 0.2，看「“猫”的概率」变成多少。</li></ol><div class="strata-widget reader-ignore" data-viz="softmax-temperature"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 概率变低，但仍排第一。温度 1.0 时“猫”占 62.4%，温度 2.0 时降到 41.7%，第二名“狗”只有 25.3%；温度 0.2 时“猫”升到 99.3%。温度把每个分数除以同一个数，只拉大或缩小差距，不改变谁高谁低。第 2 章 2.3 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：固定三个分数 [2, 1, 0]，分开调温度和随机数 u <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：固定三个分数 [2, 1, 0]，分开调温度和随机数 u”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="sampling"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>固定 u 改温度，再固定温度改 u，解释哪一个改变分布。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
