---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "CPU / GPU 工作分配"
description: "改变分工比例，找到两分支的理想平衡点。"
pageClass: strata-book
outline: [2, 2]
---

# CPU / GPU 工作分配

<div class="strata-body" v-pre>
<p class="strata-deck">改变分工比例，找到两分支的理想平衡点。</p><p class="strata-meta">实验 08 · 体系结构 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/13-cpu-gpu">第 13 章 · CPU + GPU</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>两分支被假设独立，有效速率为输入；不计实际 DRAM 争用。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>命中率 65% 时，没命中的专家可以给 CPU 算，也可以经 PCIe 给 GPU 算。怎么分，这一层最快？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 全给 CPU：省掉 PCIe 搬运</li><li><span class="strata-letter">B.</span> 全给 GPU：GPU 比 CPU 快得多</li><li><span class="strata-letter">C.</span> 两边各分一部分，让两边同时算完</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>保持「命中率 h」= 65%，把「PCIe 份额 f」拖到 0%，读右边「这一层用时」。</li><li>把「PCIe 份额 f」拖到 100%，再读「这一层用时」。</li><li>按「设为最佳份额」，读「这一层用时」和「CPU 分支 / GPU 分支」。</li></ol><div class="strata-widget reader-ignore" data-viz="layer-timeline"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>C.</strong> 两边各分一部分。f = 0% 时这一层 0.421 ms，CPU 分支是关键路径；f = 100% 时 0.400 ms，GPU 分支又成了关键路径。按「设为最佳份额」，f 变成 50%，这一层只要 0.362 ms，CPU 和 GPU 分支是 0.060 和 0.062 ms，几乎同时完成。两边同时算时，一层的时间由慢的一边决定。第 13 章 13.3 节和 13.6 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：改两条分支的有效速率，画出分工比例和用时的曲线 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：改两条分支的有效速率，画出分工比例和用时的曲线”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="hetero"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>把 PCIe 分支有效速率降一半，解释为什么不再平均分工。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
