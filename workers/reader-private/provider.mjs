// The browser never chooses a destination, model, role, or token ceiling.
export const base = 'https://api.whitzard.net/v1'
export const isModel = id => typeof id === 'string' && /^(?:openai\/)?gpt-6\.3(?:-astra)?$/i.test(id)

export function configuration(secret) {
  try {
    const { key, model, api } = JSON.parse(secret)
    if (typeof key === 'string' && /^[!-~]{8,512}$/.test(key) && isModel(model)
        && (api === 'chat' || api === 'responses')) return { key, model, api }
  } catch {}
  return null
}

export function generate({ key, model, api }, messages, signal, limit = 2048) {
  const chat = api === 'chat'
  const body = chat ? { messages, max_completion_tokens: limit } : { input: messages, max_output_tokens: limit }
  return fetch(base + (chat ? '/chat/completions' : '/responses'), {
    method: 'POST', redirect: 'error', signal,
    headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ ...body, model, stream: true, store: false }),
  })
}

// Only forward visible text and completion state. Never proxy provider events,
// headers, reasoning, tool calls, request IDs or error bodies to the reader.
async function* events(body, api) {
  const reader = body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let size = 0
  let hasText = false
  try {
    while (true) {
      const { value, done } = await reader.read()
      if ((size += value?.byteLength ?? 0) > 2 * 1024 * 1024) throw Error()
      buffer += decoder.decode(value, { stream: !done })
      const lines = buffer.split('\n')
      buffer = done ? '' : lines.pop()
      for (const line of lines) {
        if (!line.startsWith('data:')) continue
        const data = line.slice(5).trim()
        if (!data) continue
        if (data === '[DONE]') {
          if (api !== 'chat' || !hasText) throw Error()
          yield '[DONE]'
          return
        }
        const event = JSON.parse(data)
        if (event.error || ['error', 'response.failed', 'response.cancelled'].includes(event.type)) throw Error()
        const choice = api === 'chat' ? event.choices?.[0] : undefined
        const part = choice?.delta?.content ?? (api === 'responses' && event.type === 'response.output_text.delta' ? event.delta : null)
        if (typeof part === 'string' && part) {
          hasText = true
          yield JSON.stringify({ response: part })
        }
        const incomplete = api === 'responses' && event.type === 'response.incomplete'
        if (incomplete && event.response?.incomplete_details?.reason !== 'max_output_tokens') throw Error()
        if (choice?.finish_reason === 'length' || incomplete) {
          yield JSON.stringify({ choices: [{ finish_reason: 'length' }] })
        }
        if (api === 'responses' && (incomplete || event.type === 'response.completed')) {
          if (!hasText) throw Error()
          yield '[DONE]'
          return
        }
      }
      if (done) throw Error()
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
}

export function visibleStream(upstream, api) {
  if (!upstream.ok || !upstream.body || !/^text\/event-stream(?:;|$)/i.test(upstream.headers.get('content-type') || '')) {
    upstream.body?.cancel().catch(() => {})
    return null
  }
  const parts = events(upstream.body, api)
  const encoder = new TextEncoder()
  return new ReadableStream({
    async pull(controller) {
      try {
        const { value, done } = await parts.next()
        if (done) controller.close()
        else controller.enqueue(encoder.encode('data: ' + value + '\n\n'))
      } catch {
        controller.enqueue(encoder.encode('data: {"error":true}\n\n'))
        controller.close()
      }
    },
    cancel() { return parts.return() },
  })
}
