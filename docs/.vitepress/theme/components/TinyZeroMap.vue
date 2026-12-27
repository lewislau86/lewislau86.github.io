<script setup lang="ts">
import { withBase } from 'vitepress'

defineProps<{ active?: string }>()
const parts = [
  ['board', '第 0–2 章', '棋盘与对手'],
  ['search', '第 3–4 章', '模拟与搜索'],
  ['network', '第 5–7 章', '策略与价值'],
  ['training', '第 8–9 章', '自我对弈'],
  ['evaluation', '第 10–12 章', '评测与对局'],
  ['feedback', '第 13–18 章', '回报与更新'],
  ['search-budget', '第 19–22 章', '搜索与蒸馏'],
  ['continual', '第 23–26 章', '持续学习'],
  ['league', '第 27–31 章', '对手与联赛'],
  ['lab', '第 32–34 章', '个人训练场'],
]
</script>

<template>
  <nav class="zero-map reader-ignore" aria-label="TinyZero 学习路线">
    <a v-for="[id, range, title] in parts" :key="id" :href="withBase('/tinyzero/#' + id)"
       :aria-current="active === id ? 'step' : undefined">
      <small>{{ range }}</small>{{ title }}
    </a>
  </nav>
</template>

<style scoped>
.zero-map { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:8px; margin:1.4rem 0; }
.zero-map a { padding:9px; border:1px solid var(--vp-c-divider); border-radius:8px; background:var(--vp-c-bg-soft); color:var(--vp-c-text-1); font-size:14px; line-height:1.6; text-decoration:none; }
.zero-map small { display:block; color:var(--vp-c-text-2); }
.zero-map a:hover, .zero-map a[aria-current] { color:var(--vp-c-brand-1); border-color:currentColor; background:var(--vp-c-brand-soft); }
@media (max-width: 720px) { .zero-map { grid-template-columns:repeat(2,minmax(0,1fr)); } }
</style>
