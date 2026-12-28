<script setup lang="ts">
import { withBase } from 'vitepress'
</script>

<template>
  <a class="reading-link knowledge-home-button" :href="withBase('/')">
    <span aria-hidden="true">←</span> 返回知识库首页
  </a>
</template>
