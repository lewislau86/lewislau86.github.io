---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "比特与量化误差"
description: "观察离群值、位宽、scale 与 MSE。"
pageClass: strata-book
outline: [2, 2]
---

# 比特与量化误差

<div class="strata-body" v-pre>
<p class="strata-deck">观察离群值、位宽、scale 与 MSE。</p><p class="strata-meta">实验 04 · 概率与数值 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/04-quantization">第 4 章 · 量化</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>对称均匀量化；不是 IQ 系列或真实 KV 格式。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>16 个权重共用一个缩放系数 s。混进一个 −2.8 的离群值，整块的误差会怎样？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 几乎不变：只有离群值自己误差大</li><li><span class="strata-letter">B.</span> 涨几十倍：s 被撑大，小权重被取成 0</li><li><span class="strata-letter">C.</span> 变小：范围变大，刻度更准</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>保持「位数 b」= 4、「每组几个」= 16，记下右边「均方误差 MSE」。</li><li>勾上「加入一个离群值（−2.8）」，看「均方误差 MSE」和「第 1 组的缩放 s」。</li><li>再把「每组几个」从 16 拖到 4，看 MSE 和「每个权重实际占几位」。</li></ol><div class="strata-widget reader-ignore" data-viz="quant-block"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 涨几十倍。没有离群值时 s = 0.0671，MSE = 3.97e-4；加入 −2.8 后 s = 0.400，MSE = 9.69e-3，约涨到 24 倍，柱子下有 7 个小权重的编码变成 0。改成 4 个一组，MSE 降到 2.88e-3，但每个权重从 5 位涨到 8 位，因为每组要多存一个 16 位的 s。第 4 章 4.3 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：4 个数的量化表，自己调位宽和离群值倍数 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：4 个数的量化表，自己调位宽和离群值倍数”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="quant"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>记录 2/4/8 位的误差，再增加离群值，比较共享 scale 的代价。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
