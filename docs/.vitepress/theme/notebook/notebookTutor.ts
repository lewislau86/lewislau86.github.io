type TextValue = string | string[] | undefined
interface Output { output_type?: string; text?: TextValue; ename?: string; evalue?: string; traceback?: string[]; data?: Record<string, unknown> }
const text = (value: unknown) => typeof value === 'string' ? value : Array.isArray(value) && value.every(s => typeof s === 'string') ? value.join('') : ''
export const excerpt = (value: string) => value.replace(/\u001b\[[0-9;]*m/g, '').slice(0, 240)
// Only plain text is eligible. Never serialize a notebook or HTML/image payloads.
export function outputExcerpt(outputs: Output[]) {
  return excerpt(outputs.map(out => out.output_type === 'error'
    ? [out.ename, out.evalue, ...(out.traceback ?? [])].filter(Boolean).join('\n')
    : text(out.text) || text(out.data?.['text/plain'])).filter(Boolean).join('\n'))
}
export function notebookQuestion(course: string, title: string, source = '', output = '') {
  return ['请指导我完成实验。课程：' + course.slice(0, 90) + '；标题：' + title.slice(0, 100) + '。先给一个最小验证步骤。',
    source && '\n最后运行单元格的代码摘录（可能不完整）：\n' + excerpt(source),
    output && '\n该次运行的输出或报错摘录（可能不完整）：\n' + excerpt(output)].filter(Boolean).join('').slice(0, 600)
}
