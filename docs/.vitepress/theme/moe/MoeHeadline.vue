<script setup lang="ts">
// 手册封面的动画横幅（上游的 headline-iso 页面）：跟随本站的深浅色，高度随内容调整。
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useData } from 'vitepress'

const { isDark } = useData()
const frame = ref<HTMLIFrameElement | null>(null)
const height = ref(520)
const src = computed(() => `/moe-handbook-zh/headline-iso/index.html?title=0&theme=${isDark.value ? 'dark' : 'light'}`)

function onMessage(e: MessageEvent) {
  if (!e.data?.moeheadline || frame.value?.contentWindow !== e.source) return
  height.value = e.data.h
}
onMounted(() => addEventListener('message', onMessage))
onBeforeUnmount(() => removeEventListener('message', onMessage))
</script>

<template>
  <figure class="moe-headline reader-ignore">
    <iframe
      ref="frame"
      :src="src"
      title="MoE 训练终极手册：在 1,024 块 GPU 上的一个训练步"
      scrolling="no"
      :style="{ height: height + 'px' }"
    />
  </figure>
</template>
