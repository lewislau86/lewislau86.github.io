---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "历史状态预算器"
description: "用固定几何算主 KV、驻留窗口和 GDN 主状态。"
pageClass: strata-book
outline: [2, 2]
---

# 历史状态预算器

<div class="strata-body" v-pre>
<p class="strata-deck">用固定几何算主 KV、驻留窗口和 GDN 主状态。</p><p class="strata-meta">实验 10 · 模型与状态 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/08-attention-gqa-sparse">第 8 章 · 注意力、GQA 与稀疏选择</a>、<a href="/strata-inference/chapters/17-kv-capacity">第 17 章 · KV 容量、工作集与分层存储</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>量化元数据比例为人为估计；不计完整引擎开销，也不暗示格式组合都受支持。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>一段对话的上下文从 32K 拉长到 128K（4 倍），它的 KV 缓存会变成多大？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 差不多：旧历史会被压缩</li><li><span class="strata-letter">B.</span> 4 倍：每个 token 占的字节固定</li><li><span class="strata-letter">C.</span> 16 倍：注意力的计算量是 n²</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>保持 FP16，把「上下文长度」从 32,768 token 拖到 131,072 token，盯住右边「一段对话的 KV」。</li><li>按「KV 流式：关」把流式打开，看「显存合计（正在跑的那段）」和「内存合计」。</li></ol><div class="strata-widget reader-ignore" data-viz="kv-budget"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>B.</strong> 4 倍。FP16 下每个 token 的 KV 固定是 24,576 字节，32K 时一段对话是 0.75 GiB，128K 时是 3.00 GiB。n² 说的是注意力的计算量，KV 存的是每个位置一份，只随长度线性增长。打开流式后，显存合计从 3.11 GiB 降到 0.86 GiB，内存里放着 3.00 GiB 的完整历史，历史没少，只是换了地方。第 17 章 17.2 节、17.3 节和 17.5 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：多序列、驻留窗口与元数据开销的 KV 预算 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：多序列、驻留窗口与元数据开销的 KV 预算”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="kv"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>把 32K 换成 128K，再把活动序列变成五条，检查字节与 GiB。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
