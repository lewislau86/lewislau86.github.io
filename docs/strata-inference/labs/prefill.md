---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "分块与空间取舍"
description: "在显式教学成本曲线下选择可行 chunk。"
pageClass: strata-book
outline: [2, 2]
---

# 分块与空间取舍

<div class="strata-body" v-pre>
<p class="strata-deck">在显式教学成本曲线下选择可行 chunk。</p><p class="strata-meta">实验 09 · 模型与状态 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/16-prefill">第 16 章 · Prefill</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>复用曲线与每 token scratch 都是人为参数；不是 allocator 模拟。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>读题时把每块的 token 数从 1 加大到 8,192，读题速度会怎样？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 一直按比例变快：块越大越好</li><li><span class="strata-letter">B.</span> 先快速变快，到 2,048 左右就走平</li><li><span class="strata-letter">C.</span> 不变：要算的 token 总数一样</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>保持「提示词长度 N」= 32,768，把「每块 token 数 C」拖到 1，读右边「读题速度」。</li><li>把 C 依次拖到 1,024、2,048、8,192，每次读「读题速度」和「每块用时」。</li></ol><div class="strata-widget reader-ignore" data-viz="prefill-chunk"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 先快速变快，到 2,048 左右就走平。C = 1 时只有 2 token/s，1,024 时 1,683 token/s，2,048 时 2,462 token/s，8,192 时 2,490 token/s，接近上限 1 ÷ u = 2,500。每块都要花 600 ms 搬一遍权重；C × u 追上这 600 ms（C 约 1,500）以后，搬运被计算盖住，再加大块只会多占显存。第 16 章 16.4 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：加上 scratch 显存预算，找放得下的最快块 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：加上 scratch 显存预算，找放得下的最快块”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="prefill"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>先找最快的块，再排除超预算者，比较可行最优与绝对最优。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
