---
# 由 scripts/import-moe-handbook.py 从上游译本（f4ce1ef）生成，请勿手改正文
title: "1. 引言"
pageClass: moe-book
outline: [2, 3]
---

# 1. 引言 {#s-1}

<div class="moe-body" v-pre>
<p class="full">前沿模型走的是稀疏路线。<span class="sn">阅读时间：1-2 天。为获得最佳阅读体验，建议不要使用手机。</span>在 <a href="https://artificialanalysis.ai/models/open-source" target="_blank" rel="noopener">Artificial Analysis 榜单</a>上，得分最高的 20 个开放权重模型中有 18 个是混合专家模型（两个例外是排在第十二和第十三位的 Nanbeige4.3-33B 与 Qwen3.8 27B，它们是稠密模型）<sup data-k="aa-open-top"><a href="/moe-handbook-zh/references#ref-src-aa-open-top" data-footnote-ref="" target="_self">1</a></sup>。它们涵盖了五家领先实验室各自的头名模型：DeepSeek V4.1 Flash 1017、GLM-5.3、MiMo-V2.6-Pro、Ling 3.1 Flash 1019 与 MiniMax-M3.1-Flash<sup data-k="aa-open-top"><a href="/moe-handbook-zh/references#ref-src-aa-open-top" data-footnote-ref="" target="_self">1</a></sup>。</p>
<figure class="viz" style="--w:904px"> <div class="viz-box" data-name="active-vs-release" data-q="" data-w="902" data-h="551" style="max-width:904px;aspect-ratio:904/553"> <img class="viz-poster" loading="lazy" src="/moe-handbook-zh/viz/posters/active-vs-release.webp" alt="active-vs-release" width="902" height="551"> </div> <figcaption>图 1.1</figcaption> </figure> 
<p class="full">MoE 的价值在于它如何支配用于推理的算力。每个 token 只经过其中少数几个专家，因此模型可以容纳比单个 token 实际用到的多得多的参数：你在第 2 章要训练的那个小型 MoE 有 6.86B 参数，其中每个 token 激活 1.22B。把这笔推理上的节省转化为更快的训练，才是难点所在。</p><p class="full">我们此前关于训练的深度文章《<a href="https://huggingface.co/spaces/HuggingFaceTB/smol-training-playbook" target="_blank" rel="noopener">Smol Training Playbook</a>》覆盖了稠密模型的训练，但只略微涉及 MoE 设计。由于那本书的主角 SmolLM3 是稠密 transformer，它的训练不需要 MoE 特有的技术，比如<a href="https://huggingface.co/spaces/nanotron/ultrascale-playbook?section=expert_parallelism" target="_blank" rel="noopener">专家并行</a>。不过，我们仍在 playbook 的“Going Sparse: MoE”一节中扫过 MoE，以覆盖其高层设计选择：稀疏度、粒度、共享专家与负载均衡。那一节列出了分布式 MoE 训练之所以复杂的主要原因：专家放置、负载均衡与全对全通信，但没有深入具体细节<sup data-k="stp-dense"><a href="/moe-handbook-zh/references#ref-doc-0" data-footnote-ref="" target="_self">2</a></sup>。本手册就从这份清单开始。</p><p class="full">从稠密模型走到 MoE，会多出三个需要应对的挑战：一个决定每个 token 使用哪些专家的路由器，一份必须在各专家之间保持均衡的负载，以及当专家被拆分到不同 GPU 上之后、每个 MoE 层都要在那些 GPU 之间进行的<a href="https://github.com/NVIDIA/Megatron-LM/blob/d6316eb45bf1bfbb6f1f848c0b56e55166564d80/megatron/core/transformer/moe/token_dispatcher.py#L708-L727" target="_blank" rel="noopener">token 交换</a>。每个方面都带来稠密训练从未有过的设置，也带来新的失败方式。后续各章会逐项拆开这些设置、详细考察，配有可直接运行的代码，并且在多数情况下给出我们自己在集群实验中得到的直接结果与数据。</p><p class="full">一次走偏的训练只会给你一个症状，而不会给出背后的原因。下面这张地图是一个高层视图，帮你回到源头：从训练如何失败入手，找到异常行为的最早信号（矿井里的金丝雀），再去读正文中解释可能原因的那一部分。你可以把它放在手边，留到某次训练真的出问题的那天用。</p>
<figure class="viz" style="--w:1050px"> <div class="viz-box" data-name="triage-flowchart" data-q="" data-w="1048" data-h="584" style="max-width:1050px;aspect-ratio:1050/586"> <img class="viz-poster" loading="lazy" src="/moe-handbook-zh/viz/posters/triage-flowchart.webp" alt="triage-flowchart" width="1048" height="584"> </div> <figcaption>图 1.2</figcaption> </figure> 
<p class="full">开始之前，先简要说明目标读者。这本手册是写给谁的？如果你曾在 GPU 集群上训练过稠密模型、接下来想训练 MoE，它会让你有所收获。第 2 章会准备好你需要的东西，并让你在单个节点上训练那个小型 MoE。如果你更好奇 MoE 如何运作、前沿模型做了哪些选择，而不是亲手跑一个，可以直接跳到第 3 章“MoE 训练剖析”。</p>
<figure class="viz" style="--w:1014px"> <div class="viz-box" data-name="roadmap-strip" data-q="" data-w="1012" data-h="296" style="max-width:1014px;aspect-ratio:1014/298"> <img class="viz-poster" loading="lazy" src="/moe-handbook-zh/viz/posters/roadmap-strip.webp" alt="roadmap-strip" width="1012" height="296"> </div> <figcaption>图 1.3</figcaption> </figure> 
<p class="full">一旦专家分布到不同的 GPU 上，每个 MoE 层都要在它们之间交换 token，这是稠密训练从未用过的通信模式。在改动模型哪怕一行代码之前，你能确信集群的链路扛得住这种模式吗？</p>
</div>
