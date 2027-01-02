<script setup lang="ts">
import DefaultTheme, { useSidebar } from 'vitepress/theme'
import { computed, defineAsyncComponent, onMounted } from 'vue'
import { useData, useRoute } from 'vitepress'
import VisitCounter from './VisitCounter.vue'
import WalineComments from './components/WalineComments.vue'
import StudyLauncher from './reader/StudyLauncher.vue'
import { BOOKS } from './reader/books'
import ReaderLookup from './reader/ReaderLookup.vue'
import ReaderBar from './reader/ReaderBar.vue'
import NotebookLauncher from './notebook/NotebookLauncher.vue'
import ReaderHighlighter from './reader/ReaderHighlighter.vue'
import ChapterNote from './reader/ChapterNote.vue'
import BookSource from './components/BookSource.vue'
import KnowledgeHomeButton from './components/KnowledgeHomeButton.vue'
import MoeHandbook from './moe/MoeHandbook.vue'
import StrataBook from './strata/StrataBook.vue'

const MathStudyEntry = defineAsyncComponent(
  () => import('./components/MathStudyEntry.vue'),
)
const TinyZeroFigureViewer = defineAsyncComponent(
  () => import('./components/TinyZeroFigureViewer.vue'),
)
const route = useRoute()
const { frontmatter, page } = useData()
const notebook = computed(() =>
  /^([\w-]+)\/notebooks\/([\w-]+)\.md$/.exec(page.value.relativePath),
)
const { hasSidebar } = useSidebar()
// Show an optional sign-in button for this tab only. This flag grants no access.
onMounted(() => {
  const mode = new URLSearchParams(location.search).get('assistant')
  try {
    if (mode === 'private') sessionStorage.setItem('reader-show-login', '1')
    if (mode === 'free') sessionStorage.removeItem('reader-show-login')
  } catch {}
})
const showHomeButton = computed(
  () => !page.value.isNotFound && page.value.relativePath !== 'index.md',
)
const isMoeHandbook = computed(() => route.path.startsWith('/moe-handbook-zh/'))
const isStrata = computed(() => route.path.startsWith('/strata-inference/'))
// 阅读工具（书签、高亮批注、本章笔记）：文档页默认开启；站点首页、关于、讨论和 frontmatter 写了 readerTools: false 的页面（如“我的笔记”）关闭
const showReader = computed(
  () =>
    !page.value.isNotFound &&
    frontmatter.value.layout !== 'home' &&
    frontmatter.value.layout !== 'page' &&
    frontmatter.value.readerTools !== false &&
    !/^\/(?:index|about|discuss)?(?:\.html)?$/.test(route.path),
)
// Some imported book covers disable annotations. Offer the course entry alone.
const studyOnly = computed(
  () =>
    !showReader.value &&
    !page.value.isNotFound &&
    BOOKS.some(
      ([prefix]) => prefix.slice(1) + 'index.md' === page.value.relativePath,
    ),
)
const showComments = computed(
  () =>
    frontmatter.value.search !== false &&
    (/^\/(tinyllm|mini-redis|burn)\//.test(route.path) ||
      /^\/discuss(?:\.html)?$/.test(route.path)),
)
</script>

<template>
  <DefaultTheme.Layout>
    <template #sidebar-nav-before>
      <KnowledgeHomeButton v-if="showHomeButton" class="sidebar-home-link" />
    </template>
    <template #page-top>
      <div v-if="showHomeButton && !hasSidebar" class="page-home-nav">
        <KnowledgeHomeButton />
      </div>
    </template>
    <template #doc-before>
      <KnowledgeHomeButton
        v-if="showHomeButton && !hasSidebar"
        class="doc-home-link"
      />
      <ClientOnly>
        <div v-if="page.relativePath === 'index.md'" class="reader-bar">
          <ReaderLookup />
          <StudyLauncher />
          <span>查原文、问 AI，或复习学过的章节</span>
        </div>
        <ReaderBar v-if="showReader" :key="route.path" />
        <div v-else-if="studyOnly" class="reader-bar">
          <StudyLauncher :key="route.path" />
        </div>
        <MathStudyEntry
          v-if="page.relativePath.startsWith('math-for-llms/')"
          :key="page.relativePath"
        />
        <NotebookLauncher
          v-if="notebook"
          :key="page.relativePath"
          :course="notebook[1]"
          :slug="notebook[2]"
        />
      </ClientOnly>
    </template>
    <template #doc-footer-before>
      <BookSource />
    </template>
    <template #doc-after>
      <ClientOnly>
        <ChapterNote v-if="showReader" :key="route.path" />
        <WalineComments v-if="showComments" :key="route.path" />
      </ClientOnly>
    </template>
    <template #layout-bottom>
      <ClientOnly>
        <ReaderHighlighter v-if="showReader" />
        <TinyZeroFigureViewer
          v-if="
            [
              'tinyzero-course',
              'tinyllm-course',
              'math-book',
              'qwen3guard-course',
            ].includes(frontmatter.pageClass) && !notebook
          "
          :key="page.relativePath"
        />
        <MoeHandbook v-if="isMoeHandbook" />
        <StrataBook v-if="isStrata" />
      </ClientOnly>
      <VisitCounter />
    </template>
  </DefaultTheme.Layout>
</template>
