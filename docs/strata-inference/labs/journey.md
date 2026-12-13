---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "一个 token 的旅程"
description: "逐步检查消息、状态、执行与输出的边界。"
pageClass: strata-book
outline: [2, 2]
---

# 一个 token 的旅程

<div class="strata-body" v-pre>
<p class="strata-deck">逐步检查消息、状态、执行与输出的边界。</p><p class="strata-meta">实验 01 · 系统导论 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/01-token-journey">第 1 章 · 从一个 token，看见整台计算机</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>路径是教学示意；真实引擎有循环、分支与多种模式。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>提问越长，回答的第一个字出来得会怎样？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 更快：引擎已经热起来了</li><li><span class="strata-letter">B.</span> 更慢：要先把整段提问读完</li><li><span class="strata-letter">C.</span> 差不多：读题很快，可以忽略</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>拖动「提问长度」，从 4K 拖到 128K，盯住右边「等第一个字」的秒数。</li><li>再拖「回答长度」，看变的是「等第一个字」还是「写完回答」。</li></ol><div class="strata-widget reader-ignore" data-viz="first-token-wait"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 更慢。引擎要先把整段提问读完，才能写出第一个字：4K 的提问大约等 3 秒，128K 要等将近 1 分钟。写答案的速度几乎不受提问长度影响，一轮只出一个 token。这两段时间由不同的因素决定，第 1 章 1.2 节和第 16 章细讲。</p></details><h2 id="advanced" tabindex="-1">附：一个 token 经过的六个阶段（点格子查看每一步） <a class="header-anchor" href="#advanced" aria-label="Permalink to “附：一个 token 经过的六个阶段（点格子查看每一步）”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="journey"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>把每步输入输出写清，再为其中一条箭头提出一个失败案例。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
