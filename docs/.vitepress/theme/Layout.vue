<script setup lang="ts">
import DefaultTheme from 'vitepress/theme'
import { computed } from 'vue'
import { useData, useRoute, withBase } from 'vitepress'
import VisitCounter from './VisitCounter.vue'
import WalineComments from './components/WalineComments.vue'

const route = useRoute()
const { frontmatter } = useData()
const showBookHomeLink = computed(() =>
  route.path.startsWith('/representation-learning/') ||
  /^\/understanding-deep-learning\/(?:index\.html)?$/.test(route.path),
)
const showComments = computed(() =>
  frontmatter.value.search !== false &&
  (/^\/(tinyllm|mini-redis|burn)\//.test(route.path) || /^\/discuss(?:\.html)?$/.test(route.path)),
)
</script>

<template>
  <DefaultTheme.Layout>
    <template #sidebar-nav-before>
      <a v-if="showBookHomeLink" class="reading-link sidebar-home-link" :href="withBase('/')">
        <span aria-hidden="true">←</span> 返回知识库首页
      </a>
    </template>
    <template #doc-after>
      <ClientOnly>
        <WalineComments v-if="showComments" :key="route.path" />
      </ClientOnly>
    </template>
    <template #layout-bottom>
      <VisitCounter />
    </template>
  </DefaultTheme.Layout>
</template>
