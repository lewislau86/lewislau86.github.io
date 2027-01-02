<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { EditorView, lineNumbers, keymap, highlightActiveLine } from '@codemirror/view'
import { python } from '@codemirror/lang-python'
import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands'
import { defaultHighlightStyle, syntaxHighlighting } from '@codemirror/language'
const props = defineProps<{ code: string }>()
const emit = defineEmits<{ edit: [string] }>()
const host = ref<HTMLElement>()
let view: EditorView | undefined
onMounted(() => {
  view = new EditorView({
    parent: host.value,
    doc: props.code,
    extensions: [
      python(),
      lineNumbers(),
      history(),
      keymap.of([indentWithTab, ...defaultKeymap, ...historyKeymap]),
      highlightActiveLine(),
      syntaxHighlighting(defaultHighlightStyle),
      EditorView.lineWrapping,
      EditorView.contentAttributes.of({ 'aria-label': 'Python 策略代码', spellcheck: 'false' }),
      EditorView.updateListener.of((e) => {
        if (e.docChanged) emit('edit', e.state.doc.toString())
      }),
    ],
  })
})
watch(
  () => props.code,
  (code) => {
    if (view && code !== view.state.doc.toString())
      view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: code } })
  },
)
onBeforeUnmount(() => view?.destroy())
</script>
<template><div ref="host" class="ql-code" /></template>
