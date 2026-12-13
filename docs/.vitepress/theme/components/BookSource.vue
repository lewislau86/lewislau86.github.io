<script setup lang="ts">
// 转载书籍每页末尾的来源与许可说明（许可要求署名并注明改动）。
import { computed } from 'vue'
import { useRoute } from 'vitepress'

const route = useRoute()
const book = computed(() => {
  if (route.path.startsWith('/understanding-deep-learning/book/')) return 'udl'
  if (route.path.startsWith('/moe-handbook-zh/')) return 'moe'
  return null
})
</script>

<template>
  <aside v-if="book === 'udl'" class="book-source reader-ignore">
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
</template>
