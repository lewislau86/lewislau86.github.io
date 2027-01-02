import { DurableObject } from 'cloudflare:workers'
import { handle, reserve } from './service.mjs'

// One serialized, synchronous reservation per verified request across all PoPs.
// Only daily pseudonyms, timestamps and counters enter storage.
export class ReaderQuota extends DurableObject {
  consume(key, units) {
    return this.ctx.storage.transactionSync(() => reserve(this.ctx.storage.kv, key, units, Date.now()))
  }
}

export default { fetch: handle }
