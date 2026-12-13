---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "短请求为何一直等"
description: "比较 FCFS 和轮转的首 token、完成与切换成本。"
pageClass: strata-book
outline: [2, 2]
---

# 短请求为何一直等

<div class="strata-body" v-pre>
<p class="strata-deck">比较 FCFS 和轮转的首 token、完成与切换成本。</p><p class="strata-meta">实验 14 · 服务与调度 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/25-scheduler">第 25 章 · 从单序列到多用户</a>、<a href="/strata-inference/chapters/27-performance-experiments">第 27 章 · 性能实验</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>所有请求 t=0 已就绪，1 token=1ms，无真实 GPU batching 或 prefill。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>长请求 A 先到，短请求 B、C、D 紧跟着到。把轮转的时间片从 2 格调到 8 格，轮转的平均等待会怎样？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 变短：切换次数少了</li><li><span class="strata-letter">B.</span> 变长，和 FIFO 一样</li><li><span class="strata-letter">C.</span> 不变：总的活儿一样多</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>选「长请求先到」，保持「轮转的时间片（格）」= 2，按「▶ 开始比较」，读右边「FIFO 平均等待」和「轮转平均等待」。</li><li>把「轮转的时间片（格）」拖到 8，再按「▶ 开始比较」，读这两项。</li></ol><div class="strata-widget reader-ignore" data-viz="sched-race"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 变长，和 FIFO 一样。时间片 2 格时，轮转平均等待 4.25 格，FIFO 是 6.25 格；时间片 8 格时，轮转也是 6.25 格，切换从 6 次降到 3 次。8 格够 A 一口气做完，B、C、D 又被挡在 A 后面，轮转退化成先来先服务。本例没算切换成本，切换少并不省时间。第 25 章 25.2 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：输入你自己的请求长度，加上切换成本 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：输入你自己的请求长度，加上切换成本”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="scheduler"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>把切换成本提高，观察公平性改善和总吞吐之间的取舍。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
