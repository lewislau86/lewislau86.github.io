---
# 由 scripts/import-strata-textbook.py 从上游教材（0edfde0）生成，请勿手改
title: "字节分片不会等于事件"
description: "把中文流切成任意长度，增量还原事件。"
pageClass: strata-book
outline: [2, 2]
---

# 字节分片不会等于事件

<div class="strata-body" v-pre>
<p class="strata-deck">把中文流切成任意长度，增量还原事件。</p><p class="strata-meta">实验 13 · 服务与调度 · 教学推演，非硬件实测 · 对应 <a href="/strata-inference/chapters/23-token-to-api">第 23 章 · 从 token 到 API</a></p><div class="strata-callout strata-warn"><strong>模型边界：</strong>data-only JSON SSE 子集，支持本例 LF/CRLF；不实现完整 EventSource 重连。</div><h2 id="experiment" tabindex="-1">实验问题 <a class="header-anchor" href="#experiment" aria-label="Permalink to “实验问题”">&#8203;</a></h2><p><strong>回答是“你好，世界！”6 个字。网络每块最多送 7 个字节，粗心的客户端每收到一块就单独解码。屏幕上能对几个字？</strong></p><p class="strata-label">先猜一猜</p><ol class="strata-choices"><li><span class="strata-letter">A.</span> 6 个全对：字节最后都到齐了</li><li><span class="strata-letter">B.</span> 5 个左右：只错被切开的那个字</li><li><span class="strata-letter">C.</span> 一个也不对：块总切在字或事件中间</li></ol><p class="strata-label">动手验证</p><ol><li>先在上面选一个你的猜测。</li><li>保持「每块最多几个字节」= 7，按「▶▶ 全部收完」，读右边「粗心客户端丢失的文字」，再看下面两个客户端的文字。</li><li>把「每块最多几个字节」拖到 64，再按「▶▶ 全部收完」，读「粗心客户端丢失的文字」。</li></ol><div class="strata-widget reader-ignore" data-viz="sse-chunk-split"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><details class="strata-answer"><summary>对答案</summary><p><strong>C.</strong> 一个也不对。每块最多 7 字节时，126 字节被切成 34 块，粗心客户端丢了 6 个字；拖到 64 字节，只剩 5 块，还是丢 4 个字，只显示出“，！”。正确的客户端两次都显示“你好，世界！”。一个汉字占 3 字节，一条事件有二十多字节，块的边界和字、事件的边界无关，所以要先攒齐再解码、再分帧。第 23 章 23.3 节细讲。</p></details><h2 id="advanced" tabindex="-1">进阶：固定分片大小、切换 LF / CRLF，看原始事件与十六进制分片 <a class="header-anchor" href="#advanced" aria-label="Permalink to “进阶：固定分片大小、切换 LF / CRLF，看原始事件与十六进制分片”">&#8203;</a></h2><p class="strata-hint">这一部分是原书实验室里的完整参数面板。</p><div class="strata-widget reader-ignore" data-lab="sse"><p class="strata-widget-hint">交互图加载中……（需要 JavaScript）</p></div><h2 id="task" tabindex="-1">本次实验任务 <a class="header-anchor" href="#task" aria-label="Permalink to “本次实验任务”">&#8203;</a></h2><p>从 1 字节到 32 字节逐个尝试，输出必须保持“中文”。</p><p class="strata-hint">把你的判断和反例写进对应章节的“本章笔记”。</p>
</div>
