// Run from a regular terminal. No secrets in CLI arguments, environment,
// front-end variables or files. Fail closed if Access is not redirecting.
import { spawnSync } from 'node:child_process'
import { createInterface } from 'node:readline/promises'
import { Writable } from 'node:stream'
import { privateOrigin } from './service.mjs'
import { base, configuration, generate, isModel, visibleStream } from './provider.mjs'

function wrangler(args, input) {
  const result = spawnSync('npx', ['--yes', 'wrangler@4.177.0', ...args, '-c', 'wrangler.jsonc', '--name', 'lewis-reader-private'], {
    cwd: import.meta.dirname, encoding: 'utf8', timeout: 60000, input,
    env: { ...process.env, WRANGLER_WRITE_LOGS: 'false', WRANGLER_LOG_SANITIZE: 'true',
      WRANGLER_HIDE_BANNER: 'true', WRANGLER_SEND_METRICS: 'false' },
  })
  if (result.status !== 0) throw Error()
  return result.stdout
}

async function hiddenKey() {
  if (!process.stdin.isTTY || !process.stderr.isTTY) throw Error()
  process.stderr.write('Whitzard API Key（隐藏输入，按回车提交） ')
  const rl = createInterface({ input: process.stdin, terminal: true, historySize: 0,
    output: new Writable({ write(_chunk, _encoding, done) { done() } }) })
  const controller = new AbortController()
  rl.on('SIGINT', () => controller.abort())
  try {
    return (await rl.question('', { signal: controller.signal })).trim()
  } finally {
    rl.close()
    process.stderr.write('\n')
  }
}

async function setup() {
  const response = await fetch(privateOrigin + '/', { redirect: 'manual', signal: AbortSignal.timeout(10000) })
  const target = new URL(response.headers.get('location') || '/', privateOrigin)
  if (![302, 303, 307].includes(response.status) || target.protocol !== 'https:'
      || !target.hostname.endsWith('.cloudflareaccess.com') || !target.pathname.startsWith('/cdn-cgi/access/login/')) {
    return '尚未检测到 Cloudflare Access 登录跳转。请先为专属 Worker 设置邮箱策略。'
  }
  const secrets = JSON.parse(wrangler(['secret', 'list', '--format', 'json']))
  if (!secrets.some(s => s.name === 'ALLOWED_EMAILS')) return '请先设置专属 Worker 的邮箱白名单。'
  console.log('将检查模型列表，最多发送两次只要求回复 OK 的测试请求，可能消耗供应商额度。')
  console.log('验证通过后将写入或替换 lewis-reader-private 的 WHITZARD 密钥，按 Ctrl+C 可取消。')
  const key = await hiddenKey()
  if (!/^[!-~]{8,512}$/.test(key)) return '密钥格式无效。'
  const models = await fetch(base + '/models', { headers: { Authorization: 'Bearer ' + key },
    redirect: 'error', signal: AbortSignal.timeout(15000) })
  if (!models.ok) return '查询模型失败，HTTP ' + models.status + '。'
  const ids = (await models.json()).data.map(m => m.id).filter(isModel)
  const model = ids.find(id => id === 'gpt-6.3') ?? (ids.length === 1 ? ids[0] : null)
  if (!model) return '未找到唯一的 GPT 6.3 模型 ID，请核对供应商提供的准确 ID。'
  for (const api of ['chat', 'responses']) {
    const secret = JSON.stringify({ key, model, api })
    const config = configuration(secret)
    if (!config) throw Error()
    const upstream = await generate(config, [
      { role: 'system', content: 'Reply in plain text.' }, { role: 'user', content: 'Reply only OK.' },
    ], AbortSignal.timeout(45000), 128)
    if (![400, 404, 405, 422].includes(upstream.status) && !upstream.ok) {
      return '模型验证失败，HTTP ' + upstream.status + '。'
    }
    const stream = visibleStream(upstream, api)
    if (!stream || !(await new Response(stream).text()).includes('data: [DONE]')) continue
    wrangler(['secret', 'put', 'WHITZARD'], secret)
    console.log('已验证流式文本并写入专属 Worker。模型 ' + model + '，接口 ' + api + '。')
    return
  }
  return '未收到完整的流式回答，未写入密钥。'
}

try {
  const error = await setup()
  if (error) {
    console.error(error)
    process.exitCode = 1
  }
} catch {
  console.error('设置未完成。请核对终端、网络、Wrangler 登录和专属 Worker 的密钥列表。')
  process.exitCode = 1
}
