import { DurableObject } from 'cloudflare:workers'
import { reserve } from '../reader-ai/service.mjs'
import { handle } from './service.mjs'
import page from './connect.html'

// Independent of the public IP/Neuron budget. Count calls, including upstream failures.
export class PrivateQuota extends DurableObject {
  consume(key) {
    return this.ctx.storage.transactionSync(() =>
      reserve(this.ctx.storage.kv, key, 1, Date.now(), { perReader: 30, total: 100 }))
  }
}

export default {
  fetch(request, env, ctx) {
    return handle(request, env, ctx, page)
  },
}
