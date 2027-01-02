// The login window stays first-party on workers.dev. Access cookies never
// cross the channel. No third-party cookie exception or credentialed CORS.
const origin = 'https://lewis-reader-private.lewislau86.workers.dev'
const disconnected = '专属连接已断开，请重新登录。'

export function connectPrivate(signal: AbortSignal, onDisconnect: () => void) {
  return new Promise<PrivateSession>((resolve, reject) => {
    signal.throwIfAborted()
    const popup = window.open(origin + '/', '_blank', 'popup,width=460,height=600')
    if (!popup) return reject(new Error('请允许知识库打开登录窗口。'))
    const channel = new MessageChannel()
    const lifetime = new AbortController()
    let connected = false
    const timeout = window.setTimeout(() => close('登录超时，请重试。'), 180000)
    const monitor = window.setInterval(() => {
      if (popup.closed) close(disconnected)
    }, 750)
    function stopLogin() {
      window.removeEventListener('message', ready)
      signal.removeEventListener('abort', cancel)
      clearTimeout(timeout)
    }
    function cancel() { close('已取消登录。') }
    function close(reason = disconnected, closeWindow = true) {
      if (lifetime.signal.aborted) return
      stopLogin()
      clearInterval(monitor)
      channel.port1.close()
      lifetime.abort(new Error(reason))
      if (closeWindow && !popup!.closed) popup!.close()
      if (!connected) reject(new Error(reason))
      else onDisconnect()
    }
    function ready(event: MessageEvent) {
      if (event.origin !== origin || event.source !== popup || event.data !== 'reader:ready') return
      window.removeEventListener('message', ready)
      popup!.postMessage('reader:connect', origin, [channel.port2])
    }
    signal.addEventListener('abort', cancel, { once: true })
    window.addEventListener('message', ready)
    channel.port1.onmessage = ({ data }) => {
      if (data === 'reader:disconnected') return close(disconnected, false)
      if (connected || data !== 'reader:connected' || lifetime.signal.aborted) return
      stopLogin()
      connected = true
      resolve({
        close,
        ask(body, signal) {
          return ask(channel.port1, body, AbortSignal.any([signal, lifetime.signal]))
        },
      })
    }
  })
}

export interface PrivateSession {
  close: () => void
  ask: (body: string, signal: AbortSignal) => Promise<Response>
}

// Each turn has its own port so late chunks cannot enter another answer.
function ask(connection: MessagePort, body: string, signal: AbortSignal) {
  return new Promise<Response>((resolve, reject) => {
    signal.throwIfAborted()
    const { port1, port2 } = new MessageChannel()
    let stream: ReadableStreamDefaultController<Uint8Array> | undefined
    function clean() {
      signal.removeEventListener('abort', abort)
      port1.close()
    }
    function fail(error: Error) {
      if (stream) stream.error(error)
      else reject(error)
      clean()
    }
    function abort() {
      port1.postMessage('abort')
      fail(signal.reason)
    }
    signal.addEventListener('abort', abort, { once: true })
    port1.onmessage = ({ data }) => {
      if (data.error) return fail(new Error(data.error))
      if ('remaining' in data && !stream) {
        const responseBody = new ReadableStream<Uint8Array>({
          start(controller) { stream = controller },
          cancel() { port1.postMessage('abort'); clean() },
        })
        resolve(new Response(responseBody, { headers: { 'X-Questions-Remaining': data.remaining } }))
      } else if (data.done) {
        stream?.close()
        clean()
      } else if (data.chunk) stream?.enqueue(data.chunk)
    }
    connection.postMessage(body, [port2])
  })
}
