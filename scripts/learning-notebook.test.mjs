import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { notebookQuestion, outputExcerpt, excerpt } from '../docs/.vitepress/theme/notebook/notebookTutor.ts'
test('default notebook tutor payload contains only public course metadata', () => {
  const question = notebookQuestion('TinyLLM', '注意力实验')
  assert.match(question, /TinyLLM.*注意力实验/)
  assert.doesNotMatch(question, /代码摘录|报错摘录/)
  assert.ok(question.length <= 600)
})
test('only separately selected bounded code or plain-text output enters the draft', () => {
  const outputs = [{ output_type: 'display_data', data: { 'text/html': '<script>secret</script>', 'image/png': 'secret-image' } },
    { output_type: 'stream', text: ['实际输出\n'] },
    { output_type: 'error', ename: 'ValueError', evalue: '实际报错', traceback: ['\u001b[31mtrace\u001b[0m'] }]
  const output = outputExcerpt(outputs)
  assert.match(output, /实际输出[\s\S]*ValueError/)
  assert.doesNotMatch(output, /secret|\u001b/)
  assert.doesNotMatch(notebookQuestion('课程', '标题', 'code-only'), /实际输出/)
  assert.doesNotMatch(notebookQuestion('课程', '标题', '', output), /code-only/)
  assert.equal(excerpt('x'.repeat(1000)).length, 240)
  assert.ok(notebookQuestion('课'.repeat(300), '题'.repeat(300), 'x'.repeat(1000), output.repeat(100)).length <= 600)
})
test('notebook tutor requires preview and manual send and never persists excerpts', () => {
  const source = readFileSync(new URL('../docs/.vitepress/theme/notebook/NotebookLab.vue', import.meta.url), 'utf8')
  assert.match(source, /const includeCode = ref\(false\)/)
  assert.match(source, /const includeOutput = ref\(false\)/)
  assert.match(source, /密码、API Key、个人信息与本地路径/)
  assert.match(source, /initial-mode="lab" :initial-question="tutorQuestion"/)
  assert.match(source, /lookup no-save/)
  assert.doesNotMatch(source, /localStorage|sessionStorage|fetch\(/)
})
