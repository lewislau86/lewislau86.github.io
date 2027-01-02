<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Marked } from 'marked'
import DOMPurify from 'dompurify'
import katex from 'katex'
import 'katex/dist/katex.min.css'
import type { Source } from './readerSearch'

const props = defineProps<{ text: string; sources?: Source[] }>()
const target = ref<HTMLElement>()

onMounted(() => {
  const node = target.value!
  const parser = new Marked({ gfm: true, breaks: true })
  const formulas: { tex: string; display: boolean }[] = []
  parser.use({
    renderer: {
      // Treat HTML and remote resources as inert material, including inside notes.
      html: () => '',
      image: () => '',
      link({ tokens }) { return this.parser.parseInline(tokens) },
    },
    extensions: [{
      name: 'math', level: 'inline',
      start(src) { return src.indexOf('$') },
      tokenizer(src) {
        const match = /^(\${1,2})(?!\s*\$)([\s\S]+?)\1(?!\$)/.exec(src)
        if (match) return { type: 'math', raw: match[0], tex: match[2], display: match[1].length === 2 }
      },
      renderer(token) {
        const index = formulas.push({ tex: token.tex, display: token.display }) - 1
        return '<span data-math="' + index + '"></span>'
      },
    }],
  })
  try {
    const html = parser.parse(props.text, { async: false })
    const fragment = DOMPurify.sanitize(html, {
      RETURN_DOM_FRAGMENT: true,
      ALLOWED_TAGS: ['p', 'br', 'b', 'i', 'strong', 'em', 'del', 'pre', 'code', 'ul', 'ol', 'li',
        'blockquote', 'table', 'thead', 'tbody', 'tr', 'th', 'td', 'h1', 'h2', 'h3', 'h4', 'hr', 'span'],
      ALLOWED_ATTR: ['data-math'], ALLOW_DATA_ATTR: false,
    })
    // Keep Vue's initial plain text if the sanitizer cannot return a fragment.
    if (!fragment) return
    node.replaceChildren(fragment)
    // Only link to URLs from resolved local references, never a model URL.
    if (props.sources?.length) {
      const walker = document.createTreeWalker(node, NodeFilter.SHOW_TEXT)
      const nodes: Text[] = []
      while (walker.nextNode()) nodes.push(walker.currentNode as Text)
      for (const text of nodes) {
        if (text.parentElement?.closest('code,pre') || !/\[\d+\]/.test(text.data)) continue
        text.replaceWith(...text.data.split(/(\[\d+\])/).map(piece => {
          const match = /^\[(\d+)\]$/.exec(piece)
          const source = match && props.sources?.[Number(match[1]) - 1]
          if (!source) return piece
          const a = document.createElement('a')
          a.textContent = piece
          a.title = source.book + ' · ' + source.section
          a.href = source.url
          a.target = '_blank'
          a.rel = 'noopener noreferrer'
          return a
        }))
      }
    }
    for (const el of node.querySelectorAll<HTMLElement>('[data-math]')) {
      const math = formulas[Number(el.dataset.math)]
      katex.render(math.tex, el, { displayMode: math.display, trust: false, throwOnError: false,
        maxExpand: 300, maxSize: 12, strict: 'ignore' })
    }
  } catch {
    node.textContent = props.text
  }
})
</script>

<template>
  <div ref="target" class="ai-answer">{{ text }}</div>
</template>
