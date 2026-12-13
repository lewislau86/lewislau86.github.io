---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "只提交接受前缀"
description: "展示候选状态与已提交状态为何不同。"
pageClass: strata-book
outline: [2, 2]
---

# 只提交接受前缀

<div class="strata-body" v-pre>
<p class="strata-deck">展示候选状态与已提交状态为何不同。</p><p class="strata-meta">实验 12 · 投机与复用 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/18-speculative-decoding">第 18 章 · 投机解码</a>、<a href="/strata-inference/chapters/20-prefix-reuse">第 20 章 · 前缀复用、快照与写时复制</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>toy 递推 s←0.5s+t；不模拟 Verifier row 0 和目标 token 偏移。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>猜 3 个草稿，第 2 个猜错，第 3 个其实和原文一样。这一轮提交几行（n_keep）？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 1 行：有一个猜错，整轮作废</li><li><span class="strata-letter">B.</span> 2 行：只留猜错之前的前缀</li><li><span class="strata-letter">C.</span> 3 行：只扔掉猜错的那一个</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>保持「草稿长度 k」= 3，按「▶▶ 跑完这一轮」。第 1 轮 3 个草稿全对，右边「本轮提交 n_keep」是 4。</li><li>再按一次「▶▶ 跑完这一轮」，跑第 2 轮（第 2 个草稿猜错），读「本轮提交 n_keep」和「已输出 token」。</li></ol><div class="strata-widget reader-ignore" data-viz="spec-verify"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 2 行。第 2 轮只接受第 1 个草稿，n_keep = 1 + 1 = 2；「已输出 token」从 4 变成 6，多出的是接受的草稿和目标模型在猜错处自己选的 token。第 3 个草稿虽然和原文一样，可它是接在错字后面猜的，前提不成立，只能作废，它暂写的 KV 也标成待覆盖。第 18 章 18.2 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：只回退计数器会留下什么错误状态（toy 递推） <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：只回退计数器会留下什么错误状态（toy 递推）”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="commit"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>让第二份草稿拒绝，指出只回退计数器会留下哪个错误状态。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
