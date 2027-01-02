import DefaultTheme from 'vitepress/theme'
import { defineAsyncComponent } from 'vue'
import type { Theme } from 'vitepress'
import Layout from './Layout.vue'
import QwenGuardMap from './components/QwenGuardMap.vue'
import PostTrainingMap from './components/PostTrainingMap.vue'
import PostTrainingReader from './components/PostTrainingReader.vue'
import GgufMap from './components/GgufMap.vue'
import TinyLLMMap from './components/TinyLLMMap.vue'
import ThinkingActingMap from './components/ThinkingActingMap.vue'
import RepresentationLearningMap from './components/RepresentationLearningMap.vue'
import RepresentationBookHome from './components/RepresentationBookHome.vue'
import MiniRedisMap from './components/MiniRedisMap.vue'
import LearnAgentRustMap from './components/LearnAgentRustMap.vue'
import NextTokenPlayer from './components/NextTokenPlayer.vue'
import AttentionStepper from './components/AttentionStepper.vue'
import RopeSlider from './components/RopeSlider.vue'
import OptimizerRace from './components/OptimizerRace.vue'
import BackpropFlow from './components/BackpropFlow.vue'
import KVCacheRace from './components/KVCacheRace.vue'
import ResidualStreamLens from './components/ResidualStreamLens.vue'
import QuickAttention from './components/QuickAttention.vue'
import MyNotes from './reader/MyNotes.vue'
import MoeHeadline from './moe/MoeHeadline.vue'
import './style.css'
import './reader/reader.css'
import './moe/moe-book.css'
import './strata/strata-book.css'

export default {
  extends: DefaultTheme,
  Layout,
  enhanceApp({ app }) {
    app.component('QuantLab', defineAsyncComponent(() => import('./components/QuantLab.vue')))
    app.component('TinyZeroMap', defineAsyncComponent(() => import('./components/TinyZeroMap.vue')))
    app.component('TinyZeroBoard', defineAsyncComponent(() => import('./components/TinyZeroBoard.vue')))
    // 课程地图组件在 Markdown 中直接使用：<TinyLLMMap active="normalization" />
    app.component('RdfLab', defineAsyncComponent(() => import('./components/RdfLab.vue')))
    app.component('QwenGuardMap', QwenGuardMap)
    app.component('PostTrainingMap', PostTrainingMap)
    app.component('PostTrainingReader', PostTrainingReader)
    app.component('GgufMap', GgufMap)
    app.component('OpenCodeMap', defineAsyncComponent(() => import('./components/OpenCodeMap.vue')))
    app.component('MathMap', defineAsyncComponent(() => import('./components/MathMap.vue')))
    app.component('MathExperiment', defineAsyncComponent(() => import('./components/MathExperiment.vue')))
    app.component('MathLens', defineAsyncComponent(() => import('./components/MathLens.vue')))
    app.component('MathSteps', defineAsyncComponent(() => import('./components/MathSteps.vue')))
    app.component('TinyLLMMap', TinyLLMMap)
    app.component('ThinkingActingMap', ThinkingActingMap)
    app.component('RepresentationLearningMap', RepresentationLearningMap)
    app.component('RepresentationBookHome', RepresentationBookHome)
    app.component('MiniRedisMap', MiniRedisMap)
    app.component('LearnAgentRustMap', LearnAgentRustMap)
    // 逐字生成动画，数据来自 first-run.py 的真实记录：<NextTokenPlayer stage="after" />
    app.component('NextTokenPlayer', NextTokenPlayer)
    // 其余教学动画：数据都来自 scripts/data，由各章配套脚本真实运行得到
    app.component('AttentionStepper', AttentionStepper)   // 第 5 章
    app.component('RopeSlider', RopeSlider)               // 第 6 章
    app.component('OptimizerRace', OptimizerRace)         // 第 16 章
    app.component('BackpropFlow', BackpropFlow)           // 第 2 章
    app.component('KVCacheRace', KVCacheRace)             // 第 28 章
    app.component('ResidualStreamLens', ResidualStreamLens) // 第 8 章
    app.component('QuickAttention', QuickAttention)       // 30 分钟快速体验，步骤 3
    // 阅读工具的汇总页（docs/notes.md）；书签、高亮、章末笔记在 Layout.vue 里挂载
    app.component('MyNotes', MyNotes)
    // 《终极 MoE 训练手册》封面横幅（docs/moe-handbook-zh/index.md）
    app.component('MoeHeadline', MoeHeadline)
  }
} satisfies Theme
