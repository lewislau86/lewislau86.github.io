---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "缓存轨迹与冲突"
description: "对同一 trace 比较 LRU、LFU、FIFO 与八路轮换。"
pageClass: strata-book
outline: [2, 2]
---

# 缓存轨迹与冲突

<div class="strata-body" v-pre>
<p class="strata-deck">对同一 trace 比较 LRU、LFU、FIFO 与八路轮换。</p><p class="strata-meta">实验 07 · 体系结构 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/10-moe">第 10 章 · MoE</a>、<a href="/strata-inference/chapters/11-ple-and-ngram">第 11 章 · PLE 与 n-gram</a>、<a href="/strata-inference/chapters/12-expert-cache">第 12 章 · 专家缓存</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>非上游自适应专家策略；组映射用整数取模，非上游 mix。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>缓存共 16 格，按「行号 mod 2」分成 2 组、每组 8 路。9 个奇数行号轮流访问 4 遍，命中率大约多少？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 和随便放差不多：16 格装得下 9 行</li><li><span class="strata-letter">B.</span> 一半左右：两组各分到一半</li><li><span class="strata-letter">C.</span> 0%：9 行全挤进同一组的 8 格</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>点「冲突：9 个奇数行轮流来」，按「▶▶ 跑完」，读右边「组相联 + 轮换（Strata 的做法）」和「全相联 LRU（对照）」。</li><li>再点「热点：少数行反复出现」，按「▶▶ 跑完」，比较这两个命中率。</li></ol><div class="strata-widget reader-ignore" data-viz="row-cache"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>C.</strong> 0%。9 个奇数行全落进第 1 组，这组只有 8 格，每来一行都挤掉马上要用的那行：组相联 + 轮换命中 0%，同样 16 格的全相联 LRU 命中 75%。换成热点访问，两种做法都是 77%。总容量够，不等于每一组都够，这叫冲突未命中。第 11 章 11.4 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：输入你自己的访问序列，比较 LRU、LFU、FIFO 与八路轮换 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：输入你自己的访问序列，比较 LRU、LFU、FIFO 与八路轮换”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="cache"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>用 16 槽与 9 个同组奇数键，比较全相联 LRU 和八路轮换。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
