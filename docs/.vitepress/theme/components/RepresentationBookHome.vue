<script setup lang="ts">
import { withBase } from 'vitepress'
import course from '../../representation-learning-course.json'

let number = 0
const parts = course.parts.map(part => ({
  ...part, chapters: part.chapters.map(chapter => ({ ...chapter, number: ++number })),
}))
const chapters = parts.flatMap(part => part.chapters)
const written = chapters.filter(chapter => chapter.status === 'written')
const verified = chapters.filter(chapter => 'experiment_status' in chapter && chapter.experiment_status === 'verified')
const chapterHref = (slug: string) => withBase(`/representation-learning/${slug}`)
</script>

<template>
  <div class="representation-book-home">
    <header class="book-hero">
      <a class="book-back-link" :href="withBase('/')"><span aria-hidden="true">←</span> 返回知识库</a>
      <div class="book-eyebrow">表征学习 · PyTorch · 工程实践</div>
      <h1>{{ course.title }}<span>{{ course.subtitle }}</span></h1>
      <p class="book-deck">从一份原始数据出发，理解模型保留了什么、怎样学到它，以及如何用实验判断它是否有用。</p>
      <div class="book-meta" aria-label="全书结构与写作进度">
        <span><strong>{{ chapters.length }}</strong> 章</span><span><strong>{{ parts.length }}</strong> 个部分</span><span><strong>{{ written.length }}</strong> 章已成文</span>
      </div>
      <div class="book-actions">
        <a class="primary-action" href="#book-contents">浏览全书目录 ↓</a>
        <a class="secondary-action" :href="withBase('/representation-learning/reading-guide')">阅读指南 →</a>
      </div>
    </header>

    <aside class="book-progress" aria-label="当前写作状态">
      <span class="status-dot" aria-hidden="true"></span>
      <div><strong>{{ written.length }} 章正文已成文，{{ verified.length }} 章配套实验已验证。</strong><p>全书可连续阅读，逐章提供独立脚本与已执行 notebook。第 31 章包含六组论文导读与三个机制诊断，完整论文模型未复现。</p></div>
    </aside>

    <aside class="book-starter" aria-label="新手入门">
      <strong>第一次接触机器学习，从这里开始</strong>
      <p>先做<a :href="withBase('/representation-learning/reading-guide#prerequisite-check')">五题先修自测</a>，再按<a :href="withBase('/representation-learning/setup#first-notebook')">首次运行步骤</a>打开第 1 章 notebook。每章用一组手算和单参数练习搭起台阶；第 11～12 章推导与第 31 章研究理论可以第二遍回读。</p>
    </aside>

    <section class="book-routes" aria-label="按问题选择阅读路线">
      <a :href="withBase('/representation-learning/reading-guide#foundations')"><span class="route-label">从基础开始</span><strong>先建立判断表征的尺度</strong><span>学习目标、距离、结构与评估。</span></a>
      <a :href="withBase('/representation-learning/reading-guide#language')"><span class="route-label">大模型语义</span><strong>从隐藏状态到语义检索</strong><span>层、池化、句向量与领域适配。</span></a>
      <a :href="withBase('/representation-learning/reading-guide#time-series')"><span class="route-label">时间序列与 L1／L2</span><strong>让未来数据检验表征</strong><span>盘口、订单流、自监督与泛化。</span></a>
    </section>

    <section id="book-contents" class="book-contents" aria-labelledby="contents-title">
      <div class="contents-heading"><div><span class="book-eyebrow">学习路线</span><h2 id="contents-title">全书目录</h2></div><p>按学习顺序排列 · 正文与实验入口齐备</p></div>
      <section v-for="(part, index) in parts" :id="`part-${part.id}`" :key="part.id" class="book-part" :aria-labelledby="`part-title-${part.id}`">
        <header class="part-heading">
          <span class="part-index" aria-hidden="true">{{ String(index + 1).padStart(2, '0') }}</span>
          <div><span class="part-label">{{ part.label }} · {{ part.chapters.length }} 章</span><h3 :id="`part-title-${part.id}`">{{ part.name }}</h3><p>{{ part.description }}</p></div>
        </header>
        <ol class="chapter-list" :start="part.chapters[0].number">
          <li v-for="chapter in part.chapters" :key="chapter.slug" :class="{ 'is-written': chapter.status === 'written' }">
            <a :href="chapterHref(chapter.slug)">
              <span class="chapter-number" aria-hidden="true">{{ String(chapter.number).padStart(2, '0') }}</span>
              <span class="chapter-copy"><strong>{{ chapter.title }}</strong><span>{{ chapter.question }}</span></span>
              <span class="chapter-state">{{ chapter.status === 'written' ? '正文' : '提纲' }}</span><span class="chapter-arrow" aria-hidden="true">→</span>
            </a>
          </li>
        </ol>
      </section>
    </section>

    <footer class="book-home-footer">
      <strong>每章围绕一个可以检验的问题。</strong><p>具体问题 → 必要原理 → PyTorch 实现 → 受控实验 → 结果与局限。</p>
      <div><a :href="withBase('/representation-learning/setup')">实验环境与下载</a><a :href="chapterHref('what-is-a-representation')">从第 1 章开始</a><a :href="withBase('/representation-learning/references')">参考资料与来源</a><a :href="chapterHref('frontier-research')">阅读第 31 章</a></div>
    </footer>
  </div>
</template>

<style scoped>
.representation-book-home { --book-accent: var(--vp-c-brand-1); }
.book-hero { padding: 2rem 0 2.5rem; }
.book-back-link { display: inline-flex; align-items: center; gap: .4rem; margin-bottom: 1.5rem; padding: .45rem .8rem; border: 1px solid var(--vp-c-divider); border-radius: 6px; font-size: .85rem; font-weight: 550; color: var(--vp-c-text-2); text-decoration: none; }
.book-back-link:hover { color: var(--book-accent); border-color: var(--book-accent); background: var(--vp-c-bg-soft); }
.book-eyebrow { font-size: .75rem; font-weight: 650; letter-spacing: .14em; color: var(--book-accent); }
.book-hero h1 { max-width: 20em; margin: 1.2rem 0; font-size: clamp(1.85rem, 3.2vw, 2.75rem); line-height: 1.35; letter-spacing: -.035em; font-weight: 750; text-wrap: balance; }
.book-hero h1 span { display: block; margin-top: .6rem; font-size: .61em; font-weight: 450; letter-spacing: .01em; color: var(--vp-c-text-2); }
.book-deck { max-width: 38rem; margin: 1.4rem 0; line-height: 1.9; font-size: 1.03rem; color: var(--vp-c-text-2); }
.book-meta { display: flex; flex-wrap: wrap; gap: .7rem 1.5rem; margin: 1.7rem 0; color: var(--vp-c-text-2); font-size: .85rem; }
.book-meta strong { margin-right: .2rem; color: var(--vp-c-text-1); font-size: 1.15rem; font-variant-numeric: tabular-nums; }
.book-actions { display: flex; flex-wrap: wrap; gap: .7rem; }
.book-actions a { display: inline-flex; padding: .7rem 1rem; border-radius: 7px; font-weight: 600; font-size: .88rem; text-decoration: none; }
.primary-action { background: var(--vp-c-brand-1); color: var(--vp-c-bg); }
.primary-action:hover { box-shadow: 0 0 0 3px var(--vp-c-brand-soft); }
.secondary-action { border: 1px solid var(--vp-c-divider); color: var(--vp-c-text-1); }
.secondary-action:hover { background: var(--vp-c-bg-soft); }
.book-progress { display: flex; align-items: flex-start; gap: .8rem; padding: 1rem 1.1rem; border: 1px solid var(--vp-c-divider); border-left: 3px solid var(--book-accent); border-radius: 7px; background: var(--vp-c-bg-soft); }
.book-progress strong { font-size: .88rem; }
.book-progress p { margin: .35rem 0 0; font-size: .83rem; line-height: 1.75; color: var(--vp-c-text-2); }
.status-dot { width: 7px; height: 7px; margin-top: .55rem; flex-shrink: 0; border-radius: 50%; background: var(--book-accent); }
.book-starter { margin-top: 1rem; padding: 1.1rem 1.3rem; border: 1px solid var(--vp-c-divider); border-radius: 8px; }
.book-starter strong { font-size: .9rem; }
.book-starter p { margin: .5rem 0 0; color: var(--vp-c-text-2); font-size: .83rem; line-height: 1.9; }
.book-routes { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .8rem; margin: 1.5rem 0 3.5rem; }
.book-routes a { display: flex; flex-direction: column; gap: .5rem; padding: 1.1rem; border: 1px solid var(--vp-c-divider); border-radius: 8px; text-decoration: none; color: var(--vp-c-text-1); }
.book-routes a:hover { border-color: var(--book-accent); background: var(--vp-c-bg-soft); }
.route-label { font-size: .73rem; color: var(--book-accent); }
.book-routes strong { font-size: .9rem; line-height: 1.7; }
.book-routes a > span:last-child { font-size: .78rem; line-height: 1.7; color: var(--vp-c-text-2); }
.book-contents, .book-part { scroll-margin-top: 6rem; }
.contents-heading { display: flex; align-items: end; justify-content: space-between; gap: 1rem; margin-bottom: 1.6rem; }
.contents-heading h2 { margin: .4rem 0 0; border: 0; padding: 0; font-size: 1.6rem; }
.contents-heading > p { margin: 0; font-size: .78rem; color: var(--vp-c-text-2); }
.book-part { margin-bottom: 2.2rem; overflow: hidden; border: 1px solid var(--vp-c-divider); border-radius: 10px; }
.part-heading { display: flex; gap: 1rem; padding: 1.3rem; background: var(--vp-c-bg-soft); }
.part-index { margin-top: .1rem; font-size: 1.6rem; font-weight: 350; line-height: 1.5; color: var(--book-accent); font-variant-numeric: tabular-nums; }
.part-label { font-size: .72rem; color: var(--vp-c-text-2); }
.part-heading h3 { margin: .2rem 0 .4rem; font-size: 1.13rem; line-height: 1.6; }
.part-heading p { margin: 0; font-size: .82rem; line-height: 1.8; color: var(--vp-c-text-2); }
.chapter-list { margin: 0; padding: 0; list-style: none; }
.chapter-list li { margin: 0; }
.chapter-list li + li { border-top: 1px solid var(--vp-c-divider); }
.chapter-list a { display: flex; align-items: center; gap: .9rem; padding: 1rem 1.3rem; color: var(--vp-c-text-1); text-decoration: none; }
.chapter-list a:hover { background: var(--vp-c-bg-soft); }
.chapter-number { flex: 0 0 1.5rem; font-family: var(--vp-font-family-mono); font-size: .75rem; color: var(--vp-c-text-3); }
.chapter-copy { min-width: 0; flex: 1; }
.chapter-copy strong { display: block; font-size: .9rem; line-height: 1.7; font-weight: 550; }
.chapter-copy > span { display: block; margin-top: .25rem; font-size: .79rem; line-height: 1.75; color: var(--vp-c-text-2); }
.chapter-state { flex-shrink: 0; padding: .1rem .4rem; border-radius: 4px; font-size: .66rem; line-height: 1.7; color: var(--vp-c-text-2); background: var(--vp-c-default-soft); }
.chapter-arrow { color: var(--vp-c-text-3); }
.is-written .chapter-state { color: var(--book-accent); background: var(--vp-c-brand-soft); }
.is-written .chapter-copy strong { color: var(--book-accent); }
.book-home-footer { padding: 1.7rem 0 .5rem; border-top: 1px solid var(--vp-c-divider); }
.book-home-footer > strong { font-size: 1.05rem; }
.book-home-footer p { font-size: .85rem; color: var(--vp-c-text-2); line-height: 1.85; }
.book-home-footer > div { display: flex; flex-wrap: wrap; gap: 1rem; margin-top: 1rem; font-size: .8rem; }
.representation-book-home a:focus-visible { outline: 2px solid var(--book-accent); outline-offset: 4px; }
@media (max-width: 640px) {
  .book-hero { padding-top: 1rem; }
  .book-routes { grid-template-columns: 1fr; margin-bottom: 2.5rem; }
  .book-routes a { gap: .3rem; }
  .contents-heading { align-items: start; flex-direction: column; gap: .6rem; }
  .part-heading { padding: 1rem; gap: .8rem; }
  .chapter-list a { padding: .9rem; gap: .6rem; }
  .chapter-copy > span { font-size: .78rem; }
  .chapter-arrow { display: none; }
  .chapter-state { align-self: flex-start; margin-top: .2rem; }
}
</style>
