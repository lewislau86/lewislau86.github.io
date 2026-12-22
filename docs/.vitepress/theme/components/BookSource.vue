<script setup lang="ts">
// 转载书籍每页末尾的来源与许可说明（许可要求署名并注明改动）。
import { computed } from 'vue'
import { useRoute } from 'vitepress'

const route = useRoute()
const book = computed(() => {
  if (route.path.startsWith('/math-for-llms/')) return 'math'
  if (route.path.startsWith('/understanding-deep-learning/book/')) return 'udl'
  if (route.path.startsWith('/moe-handbook-zh/')) return 'moe'
  if (route.path.startsWith('/strata-inference/')) return 'strata'
  if (route.path.startsWith('/gguf-quant-internals/')) return 'gguf'
  if (route.path.startsWith('/ontology/')) return 'ontology'
  return null
})
</script>

<template>
  <aside v-if="book === 'math'" class="book-source reader-ignore">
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
</template>
