---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "把矩阵乘法算出来"
description: "改变输入，逐行显示点积与输出形状。"
pageClass: strata-book
outline: [2, 2]
---

# 把矩阵乘法算出来

<div class="strata-body" v-pre>
<p class="strata-deck">改变输入，逐行显示点积与输出形状。</p><p class="strata-meta">实验 03 · 线性代数 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/03-tensors-and-memory">第 3 章 · 张量就是带坐标的内存</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>固定 2×3 矩阵的教学 GEMV，不测硬件性能。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>一次同时算 8 个输入，而不是 1 个。乘加次数和要读的权重各会怎样？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 都涨 8 倍：每个输入都要读一遍权重</li><li><span class="strata-letter">B.</span> 乘加涨 8 倍，权重还是那 6 个</li><li><span class="strata-letter">C.</span> 都不变：矩阵没有变</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>拖动「同时算几个输入 b」，从 1 拖到 8，盯住右边「乘加次数」。</li><li>再看「每读一次权重，用几次」变成多少。</li></ol><div class="strata-widget reader-ignore" data-viz="matvec-steps"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 乘加涨 8 倍，权重还是那 6 个。b = 1 时乘加 6 次，每个权重用 1 次；b = 8 时乘加 48 次，每读一次权重用 8 次。W 只有 2 × 3 = 6 个数，读进来一次，就能给 8 个输入轮流用。b = 1 叫 GEMV，b &gt; 1 叫 GEMM，第 3 章 3.2 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：拖动 x 的三个数，看每一行的乘积与求和 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：拖动 x 的三个数，看每一行的乘积与求和”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="matrix"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>先在纸上预测结果，再改变一个输入元素看哪些输出变化。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
