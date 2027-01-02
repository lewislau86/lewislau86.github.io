<script setup lang="ts">
import { defineAsyncComponent, ref } from 'vue'
const StudyPanel = defineAsyncComponent(() => import('./StudyPanel.vue'))
const open = ref(false)
</script>

<template>
  <button class="reader-chip reader-ignore" type="button" @click="open = true">学习中心</button>
  <Teleport to="body">
    <StudyPanel v-if="open" @close="open = false" />
  </Teleport>
</template>
