---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "算力还是带宽"
description: "理论下界与 Amdahl 总体加速一起计算。"
pageClass: strata-book
outline: [2, 2]
---

# 算力还是带宽

<div class="strata-body" v-pre>
<p class="strata-deck">理论下界与 Amdahl 总体加速一起计算。</p><p class="strata-meta">实验 05 · 体系结构 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/05-performance-first-principles">第 5 章 · 性能的第一性原理</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>带宽/算力是输入假设；固定开销假设不可隐藏；不是真实显卡预测。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>写答案时一次只算 1 个 token。显卡 50 TFLOPS 的算力能用上多少？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 接近全部：显卡一直在算</li><li><span class="strata-letter">B.</span> 一半左右</li><li><span class="strata-letter">C.</span> 不到 2%：大部分时间在等数据</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>保持 FP16、「同时算几个 token（b）」= 1，读右边「能达到的算力」和「瓶颈在哪」。</li><li>把「同时算几个 token（b）」从 1 拖到 128，再读这两项。</li><li>把 b 拖回 1，点上方的「Q2_0」，再读「能达到的算力」。</li></ol><div class="strata-widget reader-ignore" data-viz="roofline-lab"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>C.</strong> 不到 2%。b = 1、FP16 时，算术强度 I = 1，只能用到 0.672 TFLOPS，约是上限的 1.3%，瓶颈是带宽。b = 128 时 I = 128，越过拐点（约 74），能用满 50 TFLOPS。换成 Q2_0，同样 b = 1，I 约 7.11，能用到 4.78 TFLOPS。速度由每读 1 字节做几次运算决定，第 5 章 5.2 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：自己设工作量、带宽和算力，算时间下界与整体加速 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：自己设工作量、带宽和算力，算时间下界与整体加速”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="roofline"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>把某阶段加速翻倍，观察端到端收益为何没有翻倍。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
