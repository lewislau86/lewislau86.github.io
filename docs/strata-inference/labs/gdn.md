---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "递归的一次更新"
description: "一维化 GDN，比较正确和错误的更新顺序。"
pageClass: strata-book
outline: [2, 2]
---

# 递归的一次更新

<div class="strata-body" v-pre>
<p class="strata-deck">一维化 GDN，比较正确和错误的更新顺序。</p><p class="strata-meta">实验 06 · 模型与状态 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/09-gated-deltanet">第 9 章 · GDN</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>仅一个标量状态，没有真实多头、投影、卷积与归一化。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>同一组参数，“先写入再衰减”和“先衰减再写入”，算出的新状态一样吗？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 一样：只是换了先后</li><li><span class="strata-letter">B.</span> 不一样：错序把刚写进的内容也打了折</li><li><span class="strata-letter">C.</span> 不一样：错序会算出 NaN 或报错</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>点「课本例子」，再按「▶▶ 算完」，看右边「两者相差」。</li><li>把「衰减 α」从 0.5 拖到 1，再按「▶▶ 算完」，看「两者相差」。</li></ol><div class="strata-widget reader-ignore" data-viz="gdn-order"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 不一样。课本例子（α = 0.5）里，先衰减再写入得 1.5，先写入再衰减得 1.125，两者相差 -0.375。错序把刚写进去的 0.25 也乘了 α，等于刚记下就忘掉一半。α = 1 时两种顺序都得 2.25，相差 0，所以只在 α ≠ 1 时看得出错。两个结果都是正常的有限数，不会报错。第 9 章 9.4 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：一维 GDN 逐项表，自己设 S、α、β、k、v <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：一维 GDN 逐项表，自己设 S、α、β、k、v”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="gdn"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>设置 α=0、β=0 或 k=0，逐项验证边界性质。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
