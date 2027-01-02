import { existsSync, readFileSync } from 'node:fs'
import { defineConfig } from 'vitepress'
import * as sfc from 'vue/compiler-sfc'
import { servePython, copyPython } from './notebook-runtime.ts'
import { leanChunks } from './lean-chunks.ts'
import postSidebar from './post-training-sidebar.json' with { type: 'json' }
import tinyZeroSidebar from './tinyzero-sidebar.json' with { type: 'json' }
import deepRlSidebar from './deep-rl-sidebar.json' with { type: 'json' }
import datawhaleSidebar from './post-training-datawhale-sidebar.json' with { type: 'json' }
import rlhfSidebar from './post-training-rlhf-sidebar.json' with { type: 'json' }
import alignmentSidebar from './post-training-alignment-sidebar.json' with { type: 'json' }
import mathSidebar from './math-for-llms-sidebar.json' with { type: 'json' }
import guardSidebar from './qwen3guard-sidebar.json' with { type: 'json' }
import tinyllmSidebar from './tinyllm-sidebar.json' with { type: 'json' }
import miniRedisSidebar from './mini-redis-sidebar.json' with { type: 'json' }
import miniRedisSourceSidebar from './mini-redis-source-sidebar.json' with { type: 'json' }
import burnSidebar from './burn-sidebar.json' with { type: 'json' }
import learnAgentRustSidebar from './learn-agent-rust-sidebar.json' with { type: 'json' }
import opencodeSourceSidebar from './opencode-source-sidebar.json' with { type: 'json' }
import thinkingAndActingSidebar from './thinking-and-acting-sidebar.json' with { type: 'json' }
import nautilusTraderSidebar from './nautilus-trader-sidebar.json' with { type: 'json' }
import representationLearningSidebar from './representation-learning-sidebar.json' with { type: 'json' }
import understandingDeepLearningSidebar from './understanding-deep-learning-sidebar.json' with { type: 'json' }
import moeHandbookSidebar from './moe-handbook-sidebar.json' with { type: 'json' }
import ontologySidebar from './ontology-sidebar.json' with { type: 'json' }
import ggufSidebar from './gguf-quant-internals-sidebar.json' with { type: 'json' }
import strataInferenceSidebar from './strata-inference-sidebar.json' with { type: 'json' }

// plugin-vue 会为热更新保留每个页面的描述符。生产构建只需在当前
// Markdown 页编译期间保留模板语法树，下一轮 SSR 会重新解析页面。
const templates = new Map<string, NonNullable<sfc.SFCDescriptor['template']>>()

// Embed a single flag. The full learning index is fetched only when the reader opens the panel.
const learningFile = new URL('../public/reader-rag/learning.json', import.meta.url)
const chapters = new Set<string>(existsSync(learningFile)
  ? JSON.parse(readFileSync(learningFile, 'utf8')).map((e: { slug: string }) => e.slug + '.md') : [])

export default defineConfig({
  transformPageData(page) {
    if (chapters.has(page.relativePath)) page.frontmatter.studyChapter = true
  },
  lang: 'zh-CN',
  title: 'Lewis 的知识库',
  description: '按主题整理技术研究、项目文档与学习笔记。',
  base: '/',
  srcExclude: ['public/**'],
  buildConcurrency: 4,
  vue: process.env.NODE_ENV === 'production' ? {
    compiler: {
      ...sfc,
      parse(source, options) {
        const result = sfc.parse(source, options)
        const { filename, template } = result.descriptor
        if (filename.endsWith('.md') && template) templates.set(filename, template)
        return result
      },
    },
  } : undefined,
  vite: {
    build: {
      // 保留升级前 Vite 6 的浏览器编译目标。
      target: ['es2020', 'edge88', 'firefox78', 'chrome87', 'safari14'],
    },
    plugins: [
      servePython,
      leanChunks(),
      {
        name: 'release-compiled-pages',
        apply: 'build',
        enforce: 'post',
        transform(_, id) {
          const template = templates.get(id)
          if (!template) return
          delete template.ast
          templates.delete(id)
        },
        buildEnd() {
          templates.clear()
          sfc.parseCache.clear()
        },
        writeBundle: {
          order: 'post',
          sequential: true,
          handler(_, bundle) {
            // VitePress 在渲染 HTML 时仍持有两份打包结果。写盘后释放
            // 打包器的模块源码 getter，保留路由预加载所需的 moduleIds 和 imports。
            for (const chunk of Object.values(bundle)) {
              if (chunk.type === 'chunk') chunk.modules = {}
            }
          },
        },
      },
    ],
    optimizeDeps: {
      include: ['@waline/client', '@jupyter-kit/vue', '@jupyter-kit/editor-codemirror', '@codemirror/lang-python', '@codemirror/view', '@codemirror/commands', '@codemirror/language', 'dompurify', 'katex', 'marked'],
    },
  },
  buildEnd: ({ outDir }) => copyPython(outDir),
  markdown: { math: true, languageAlias: { compile_fail: 'rust', trig: 'turtle' } },
  sitemap: { hostname: 'https://lewislau86.github.io' },
  head: [['link', { rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' }]],
  themeConfig: {
    logo: '/favicon.svg',
    nav: [
      { text: '文档', link: '/' },
      {
        text: '数学基础',
        activeMatch: '^/math-for-llms/',
        items: [{ text: '大模型的数学底座', link: '/math-for-llms/' }]
      },
      {
        text: '深度学习',
        activeMatch: '^/(tinyllm|moe-handbook-zh|understanding-deep-learning|representation-learning|gguf-quant-internals|strata-inference|deep-rl|tinyzero)/',
        items: [
          { text: '理解深度学习', link: '/understanding-deep-learning/' },
          { text: 'TinyLLM', link: '/tinyllm/' },
          { text: '表征学习', link: '/representation-learning/' },
          { text: 'MoE 手册', link: '/moe-handbook-zh/' },
          { text: 'GGUF 量化内幕', link: '/gguf-quant-internals/' },
          { text: '推理系统 · Strata', link: '/strata-inference/' },
          { text: '深度强化学习 · Hugging Face', link: '/deep-rl/' },
          { text: 'TinyZero · 五子棋实战', link: '/tinyzero/' }
        ]
      },
      {
        text: 'Agent',
        activeMatch: '^/(learn-agent-rust|opencode-source|qwen3guard)/',
        items: [
          { text: 'Learn Agent by Rust', link: '/learn-agent-rust/' },
          { text: 'OpenCode 源码中文详解', link: '/opencode-source/' },
          { text: '智能体内容安全审核技术研究', link: '/qwen3guard/' }
        ]
      },
      { text: '本体工程', link: '/ontology/', activeMatch: '^/ontology/' },
      { text: '论文研读', link: '/thinking-and-acting/', activeMatch: '^/thinking-and-acting/' },
      {
        text: '工程实践',
        activeMatch: '^/(mini-redis|burn|nautilus-trader)/',
        items: [
          { text: 'mini-redis', link: '/mini-redis/' },
          { text: 'Burn', link: '/burn/' },
          { text: 'NautilusTrader', link: '/nautilus-trader/' }
        ]
      },
      { text: '我的笔记', link: '/notes' },
      { text: '讨论', link: '/discuss' },
      { text: '关于', link: '/about' },
      { text: '后训练', activeMatch: '^/post-training/', items: postSidebar[0].items }
    ],
    sidebar: {
      '/deep-rl/': deepRlSidebar,
      '/tinyzero/': tinyZeroSidebar,
      '/post-training/datawhale/': datawhaleSidebar,
      '/post-training/rlhf/': rlhfSidebar,
      '/post-training/alignment/': alignmentSidebar,
      '/post-training/notebooks/': datawhaleSidebar,
      '/post-training/': postSidebar,
      '/math-for-llms/': mathSidebar,
      '/representation-learning/': representationLearningSidebar,
      '/understanding-deep-learning/': understandingDeepLearningSidebar,
      '/moe-handbook-zh/': moeHandbookSidebar,
      '/ontology/': ontologySidebar,
      '/gguf-quant-internals/': ggufSidebar,
      '/strata-inference/': strataInferenceSidebar,
      '/thinking-and-acting/': thinkingAndActingSidebar,
      '/nautilus-trader/': nautilusTraderSidebar,
      '/qwen3guard/': guardSidebar,
      '/learn-agent-rust/': learnAgentRustSidebar,
      '/opencode-source/': opencodeSourceSidebar,
      '/burn/': burnSidebar,
      '/tinyllm/': tinyllmSidebar,
      '/mini-redis/source/': miniRedisSourceSidebar,
      '/mini-redis/': miniRedisSidebar,
      '/': [
      {
        text: '知识库',
        items: [
          { text: '我的笔记', link: '/notes' },
          { text: '关于', link: '/about' }
        ]
      },
      {
        text: '数学基础',
        collapsed: false,
        items: [{ text: '大模型的数学底座', link: '/math-for-llms/' }]
      },
      {
        text: '深度学习 · 从基础到进阶',
        collapsed: false,
        items: [
          { text: '理解深度学习', link: '/understanding-deep-learning/' },
          { text: 'TinyLLM · 从零搭建语言模型', link: '/tinyllm/' },
          { text: '深度表征学习工程实践', link: '/representation-learning/' },
          { text: '终极 MoE 训练手册', link: '/moe-handbook-zh/' },
          { text: 'GGUF 量化内幕', link: '/gguf-quant-internals/' },
          { text: '从 Strata 学推理系统', link: '/strata-inference/' },
          { text: '深度强化学习 · Hugging Face', link: '/deep-rl/' },
          { text: 'TinyZero · 五子棋实战', link: '/tinyzero/' }
        ]
      },
      {
        text: 'Agent 工程实践',
        collapsed: false,
        items: [
          { text: 'Learn Agent by Rust', link: '/learn-agent-rust/' },
          { text: 'OpenCode 源码中文详解', link: '/opencode-source/' },
          { text: '智能体内容安全审核技术研究', link: '/qwen3guard/' }
        ]
      },
      {
        text: '本体工程',
        collapsed: false,
        items: [
          { text: '从业务语义到可信智能系统', link: '/ontology/' }
        ]
      },
      {
        text: '论文研读 · 从经典到前沿',
        collapsed: false,
        items: [
          { text: '思考与行动之间 · 论文研读', link: '/thinking-and-acting/' }
        ]
      },
      {
        text: 'Rust 与系统工程',
        collapsed: false,
        items: [
          { text: 'mini-redis 源码分析', link: '/mini-redis/' },
          { text: 'Burn · 深度学习框架', link: '/burn/' }
        ]
      },
      {
        text: '量化交易',
        collapsed: false,
        items: [
          { text: '深入理解 NautilusTrader', link: '/nautilus-trader/' }
        ]
      },
      {
        text: '使用指南',
        collapsed: false,
        items: [
          { text: '新增与发布文档', link: '/guide/writing' },
          { text: '课程写作规范', link: '/guide/course-conventions' },
          { text: 'Markdown 写作示例', link: '/guide/markdown' }
        ]
      },
      { ...postSidebar[0], collapsed: false }
      ]
    },
    notFound: {
      title: '文档未找到',
      quote: '这篇文档可能已移动或尚未创建，请返回首页查找。',
      linkLabel: '返回知识库首页',
      linkText: '返回知识库首页'
    },
    outline: { level: [2, 3], label: '本页目录' },
    docFooter: { prev: '上一篇', next: '下一篇' },
    sidebarMenuLabel: '文档目录',
    returnToTopLabel: '返回顶部',
    darkModeSwitchLabel: '外观',
    lightModeSwitchTitle: '切换为浅色模式',
    darkModeSwitchTitle: '切换为深色模式',
    skipToContentLabel: '跳转到正文',
    editLink: {
      pattern: 'https://github.com/lewislau86/lewislau86.github.io/edit/master/docs/:path',
      text: '在 GitHub 上编辑此页'
    },
    socialLinks: [{ icon: 'github', link: 'https://github.com/lewislau86/lewislau86.github.io' }],
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: {
            // 默认分词按空白/标点切分，整段中文会成为一个 token，只有前缀能命中。
            // 汉字切成相邻二字组（单字词保留单字），让“隐藏向量”这类词可以被子串检索到。
            // 不为所有汉字建单字索引，避免“的/一/是”等高频字把结果冲散。
            // 该函数会被序列化到浏览器执行，必须自包含，不能引用外部变量。
            tokenize: (text: string) => {
              const tokens: string[] = []
              if (typeof text !== 'string' || text.length === 0) return tokens
              const parts = text.toLowerCase().match(/[\p{Script=Han}]+|\d+(?:\.\d+)+|[a-z0-9_]+/gu) ?? []
              for (const part of parts) {
                if (!/^\p{Script=Han}/u.test(part)) {
                  tokens.push(part)
                  continue
                }
                const chars = Array.from(part)
                if (chars.length === 1) {
                  tokens.push(chars[0])
                  continue
                }
                for (let i = 0; i < chars.length - 1; i++) {
                  tokens.push(chars[i] + chars[i + 1])
                }
              }
              return tokens
            }
          }
        },
        locales: {
          root: {
            translations: {
              button: { buttonText: '搜索文档', buttonAriaLabel: '搜索文档' },
              modal: {
                displayDetails: '显示详细内容',
                resetButtonTitle: '清除搜索',
                backButtonTitle: '关闭搜索',
                noResultsText: '没有找到相关内容',
                footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' }
              }
            }
          }
        }
      }
    }
  }
})
