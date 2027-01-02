import { messagesFor, readBody, validBody } from '../reader-ai/service.mjs'
import { loadSources } from '../reader-ai/sources.mjs'
import { configuration, generate, visibleStream } from './provider.mjs'

export const privateOrigin = 'https://lewis-reader-private.lewislau86.workers.dev'
const site = 'https://lewislau86.github.io'

async function authorizedEmail(env, ctx) {
  // ctx.access belongs to the directly invoked Worker. Do not trust request
  // headers, query parameters, or a client's assertion about its identity.
  if (!ctx?.access || !env.ALLOWED_EMAILS) return
  const identity = await ctx.access.getIdentity()
  const email = identity?.email?.trim().toLowerCase()
  if (!email || !/^[^\s,@*]+@[^\s,@*]+$/.test(email)) return
  if (env.ALLOWED_EMAILS.split(',').some(e => e.trim().toLowerCase() === email)) return email
}

export async function handle(request, env, ctx, page) {
  const headers = new Headers({
    'Cache-Control': 'private, no-store', 'Referrer-Policy': 'no-referrer',
    'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
    'Content-Security-Policy': "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
  })
  const fail = (status, error) => Response.json({ error }, { status, headers })
  const url = new URL(request.url)
  const email = await authorizedEmail(env, ctx).catch(() => null)
  if (url.origin !== privateOrigin || !email) return fail(403, '请使用已授权的邮箱登录。')
  const config = configuration(env.WHITZARD)
  if (!config || !env.QUOTA) return fail(503, '专属助教尚未配置完成。')
  if (request.method === 'GET' && url.pathname === '/') {
    const nonce = crypto.randomUUID()
    headers.set('Content-Type', 'text/html; charset=utf-8')
    headers.set('Content-Security-Policy', "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; connect-src 'self'; script-src 'nonce-" + nonce + "'; style-src 'nonce-" + nonce + "'")
    return new Response(page.replaceAll('__NONCE__', nonce).replaceAll('__SITE__', site), { headers })
  }
  if (url.pathname !== '/ask') return fail(404, '路径无效。')
  if (request.method !== 'POST') return fail(405, '仅支持 POST。')
  if (request.headers.get('Origin') !== privateOrigin) return fail(403, '请从登录窗口发起请求。')
  if (request.headers.get('Content-Type')?.split(';')[0].trim().toLowerCase() !== 'application/json') {
    return fail(415, '需要 JSON 请求。')
  }
  const body = await readBody(request).catch(() => null)
  if (!validBody(body)) return fail(400, '请检查选文、问题和原文编号。')
  try {
    const sources = body.sourceIds ? await loadSources(body.sourceIds, site, AbortSignal.timeout(8000)) : []
    const messages = messagesFor(body, sources)
    if (!messages) return fail(400, '请检查问题和原文。')
    const day = Math.floor(Date.now() / 86400000)
    const bytes = new TextEncoder().encode(day + ':' + email)
    const digest = await crypto.subtle.digest('SHA-256', bytes)
    const id = Array.from(new Uint8Array(digest, 0, 16), b => b.toString(16).padStart(2, '0')).join('')
    const quota = await env.QUOTA.getByName('private').consume(id)
    if (quota.error) {
      headers.set('Retry-After', String(quota.retry))
      return fail(429, quota.error)
    }
    const signal = AbortSignal.any([request.signal, AbortSignal.timeout(75000)])
    const upstream = await generate(config, messages, signal)
    const stream = visibleStream(upstream, config.api)
    if (!stream) return fail(upstream.status === 429 ? 429 : 502, '专属模型暂时不可用，请稍后再试。')
    headers.set('X-Questions-Remaining', String(quota.remaining))
    headers.set('Content-Type', 'text/event-stream; charset=utf-8')
    return new Response(stream, { headers })
  } catch {
    return fail(503, '无法核对原文或连接专属模型，请稍后重试。')
  }
}
