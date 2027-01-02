<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Marked } from 'marked'
import DOMPurify from 'dompurify'
import katex from 'katex'
import 'katex/dist/katex.min.css'

const props = defineProps<{ text: string }>()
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
    node.replaceChildren(DOMPurify.sanitize(html, {
      RETURN_DOM_FRAGMENT: true,
      ALLOWED_TAGS: ['p', 'br', 'b', 'i', 'strong', 'em', 'del', 'pre', 'code', 'ul', 'ol', 'li',
        'blockquote', 'table', 'thead', 'tbody', 'tr', 'th', 'td', 'h1', 'h2', 'h3', 'h4', 'hr', 'span'],
      ALLOWED_ATTR: ['data-math'], ALLOW_DATA_ATTR: false,
    }))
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
