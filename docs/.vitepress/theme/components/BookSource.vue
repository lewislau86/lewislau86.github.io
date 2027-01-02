<script setup lang="ts">
// 转载书籍每页末尾的来源与许可说明（许可要求署名并注明改动）。
import { computed } from 'vue'
import { useRoute } from 'vitepress'

const props = defineProps<{ path?: string }>()
const route = useRoute()
const book = computed(() => {
  const path = props.path ?? route.path
  if (path.startsWith('/math-for-llms/')) return 'math'
  if (path.startsWith('/opencode-source/')) return 'opencode'
  if (path.startsWith('/understanding-deep-learning/book/')) return 'udl'
  if (path.startsWith('/moe-handbook-zh/')) return 'moe'
  if (path.startsWith('/strata-inference/')) return 'strata'
  if (path.startsWith('/gguf-quant-internals/')) return 'gguf'
  if (path.startsWith('/ontology/')) return 'ontology'
  if (path.startsWith('/deep-rl/')) return 'deep-rl'
  if (/^\/post-training\/(datawhale|notebooks)\//.test(path)) return 'datawhale'
  if (path.startsWith('/post-training/rlhf/')) return 'rlhf'
  if (path.startsWith('/post-training/alignment/')) return 'alignment'
  return null
})
</script>

<template>
  <aside v-if="book === 'opencode'" class="book-source reader-ignore">
    本书基于 Ubik42 的
    <a href="https://github.com/Ubik42/OpencodeSrcChineseDoc/tree/33c65dbaeb347bf53054d1358ff86cfd0cc34d52" target="_blank" rel="noopener">《OpenCode 源码中文详解》</a>
    （原作者说明文档由 Claude Opus 4.5 生成），原书讲解对象为 2026 年 1 月源码快照。
    本站按官方 <a href="https://github.com/anomalyco/opencode/tree/657986ab28c2a3155d851cc989a58fa7706734d7" target="_blank" rel="noopener">2026 年 12 月 28 日 dev 提交 657986a</a>
    重新校订正文，补充 Effect、AI 运行时、Code Mode、记忆与上下文专题及配图，原书保留为下载归档。
    中文原文按 <a href="/opencode-source/LICENSE.txt">MIT 许可</a>改编；源码版权归 OpenCode 作者，
    <a href="/opencode-source/LICENSE-opencode.txt">原许可证</a>随书保留。
    <a href="/opencode-source/NOTICE.txt">改动说明</a> · <a href="/opencode-source/version-guide">版本与验证范围</a>。
    非 OpenCode 官方文档；以固定源码研读为主；记忆专题离线测试范围见版本页，未运行上游全套测试或真实模型。
  </aside>
  <aside v-else-if="book === 'math'" class="book-source reader-ignore">
    译编自 RiazML 的
    <a href="https://github.com/RiazML/math-for-llms/tree/1fd3d13a099df97532bcfcb356535c1cc57afdba" target="_blank" rel="noopener">Math for LLMs</a>
    （Copyright © 2025 RiazML，<a href="/math-for-llms/LICENSE.txt">MIT 许可证全文</a>）。
    本站合并重复段落，补充中文推导、配图与可运行实验。非官方中文译编。
  </aside>
  <aside v-else-if="book === 'udl'" class="book-source reader-ignore">
    本书为 Simon J. D. Prince《Understanding Deep Learning》（MIT Press）的中文译本，译文来自
    <a href="https://github.com/happydog-intj/understanding-deep-learning-zh" target="_blank" rel="noopener">happydog-intj 翻译项目</a>，
    按 <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/" target="_blank" rel="noopener">CC BY-NC-ND 4.0</a>
    转载，仅供非商业学习交流；本站未改动译文，只调整了排版。原书版权归作者所有，英文版与配套资源见
    <a href="https://udlbook.github.io/udlbook/" target="_blank" rel="noopener">作者官网</a>。
  </aside>
  <aside v-else-if="book === 'moe'" class="book-source reader-ignore">
    本书译自 Hugging Face 的
    <a href="https://huggingface.co/spaces/huggingface/moe-blogpost" target="_blank" rel="noopener">The Ultimate MoE Training Handbook</a>
    （Nouamane Tazi、Leandro von Werra、Thomas Wolf），中文译者
    <a href="https://github.com/leonyuhe/moe-handbook-zh" target="_blank" rel="noopener">leonyuhe</a>，
    按 <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a> 转载。
    本站把原来的单页按章拆分并换成本站排版，译文未改动；交互图来自原作。
  </aside>
  <aside v-else-if="book === 'strata'" class="book-source reader-ignore">
    本书转载自 Jackwwg83 的
    <a href="https://github.com/Jackwwg83/strata-inference-textbook" target="_blank" rel="noopener">《从 Strata 学推理系统》</a>
    （AI 辅助编写，非 Strata 官方作品），正文按
    <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans" target="_blank" rel="noopener">CC BY-SA 4.0</a>
    转载并以同一许可共享，交互图的教学代码为 MIT。本站换成了本站排版、自测题改为折叠答案，正文文字未改动；
    <a href="/strata-inference/NOTICE.txt" target="_blank">改动说明</a>。
  </aside>
  <aside v-else-if="book === 'ontology'" class="book-source reader-ignore">
    本书由广州启明致远编写，原作见
    <a href="https://github.com/utopian-yuan/ontology-book" target="_blank" rel="noopener">《本体工程：从业务语义到可信智能系统》</a>。
    本站调整了目录、导航、图注和脚注，按 <a href="/ontology/license.txt" target="_blank" rel="noopener">MIT 许可</a> 转载。第三方资料遵循各自许可。
  </aside>
  <aside v-else-if="book === 'gguf'" class="book-source reader-ignore">
    本书改编自 Datawhale 的
    <a href="https://github.com/datawhalechina/gguf-quant-internals" target="_blank" rel="noopener">《GGUF 量化内幕》</a>（项目负责人张子辰）。
    本站调整了版式与导航，补充导读和自测，校订部分算例与附录代码。原作与本站改编版均按
    <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans" target="_blank" rel="noopener">CC BY-NC-SA 4.0</a>
    共享，仅供非商业使用。
  </aside>
  <aside v-else-if="book === 'deep-rl'" class="book-source reader-ignore">
    原课由 Thomas Simonini、Omar Sanseviero 与
    <a href="https://github.com/huggingface/deep-rl-class" target="_blank" rel="noopener">Hugging Face 团队</a>编写，
    译文与实验来自<a href="https://github.com/huggingface-cn/deep-rl-class-zh-CN/tree/98e99e1021913ffecf261519155e6cd518726592" target="_blank" rel="noopener">中文社区版（98e99e1）</a>。
    本站调整导航、排版、公式和链接，补充导读，将测验改为折叠答案，并据英文稿补齐第 1 单元的选项。
    按 <a href="/deep-rl/LICENSE.txt">Apache 2.0</a> 转载，第三方材料遵循各自许可。
  </aside>
  <aside v-else-if="book === 'datawhale'" class="book-source reader-ignore">
    来源为 <a href="https://github.com/datawhalechina/post-training-of-llms/tree/caeb066fb13ff059e2572c7d067be532d47d3441" target="_blank" rel="noopener">Datawhale 中文教程</a>，
    基于 <a href="https://www.deeplearning.ai/short-courses/post-training-of-llms/" target="_blank" rel="noopener">DeepLearning.AI 原课</a>。
    本站调整了排版、公式与导航，补充导读和自测，按
    <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans" target="_blank" rel="noopener">CC BY-NC-SA 4.0</a>
    非商业共享。原课与第三方材料保留各自权利。
  </aside>
  <aside v-else-if="book === 'rlhf'" class="book-source reader-ignore">
    <a href="https://github.com/natolambert/rlhf-book" target="_blank" rel="noopener">Nathan Lambert 原著</a>，
    <a href="https://github.com/jweihe/RLHF-book-Chinese/tree/af321f73f469019b9d481a4fd96403c9b6a871f1" target="_blank" rel="noopener">Junwei He 维护中文译本（af321f7）</a>。
    本站调整导航、排版与交叉引用，补充导读和自测。正文按
    <a href="/post-training/rlhf/LICENSE-Content.txt">CC BY-NC-SA 4.0</a> 非商业共享，
    代码按 <a href="/post-training/rlhf/LICENSE-Code.txt">MIT 许可</a>，插图与引用材料遵循原署名和许可。
  </aside>
  <aside v-else-if="book === 'alignment'" class="book-source reader-ignore">
    本站独立编写导读与练习，配合
    <a href="https://github.com/2218342221/llm-post-training-book/tree/aecf554f9f4ff3a71cc950fc862036bff5a2d980" target="_blank" rel="noopener">《大模型后训练：对齐、推理与智能体》2026 年 7 月版</a>
    阅读。中文 PDF 由<a href="https://2218342221.github.io/llm-post-training-book/" target="_blank" rel="noopener">原书网站</a>提供，版权归原作者所有。
  </aside>
</template>
