/* 由 scripts/import-strata-textbook.py 合并：上游 src/viz/*.math.js（MIT） */
/* Pure numbers behind the chapter 01 widgets. Teaching arithmetic on upstream measurements.
   Speeds: docs/DETAILS.md L31-55 at the pinned commit (Q2_0, RTX 5070 12 GB, engine 0.1.26, MTP on). */
(function (root) {
  'use strict';
  // k = prompt length in K tokens (1K = 1,024 here, a teaching convention); prefill and decode in tokens/s.
  const SPEEDS = [
    { k: 1, prefill: 536, decode: 87.3 },
    { k: 4, prefill: 1299, decode: 93.0 },
    { k: 32, prefill: 2171, decode: 81.8 },
    { k: 64, prefill: 2126, decode: 76.2 },
    { k: 128, prefill: 2107, decode: 73.7 },
  ];

  // Seconds until the first answer token, and seconds to write `answerTokens` more.
  function waitTimes(i, answerTokens) {
    const s = SPEEDS[i];
    if (!s) throw new Error('没有这个长度的实测数据');
    if (!Number.isInteger(answerTokens) || answerTokens < 1) throw new Error('回答长度必须是正整数');
    const promptTokens = s.k * 1024;
    const firstS = promptTokens / s.prefill, answerS = answerTokens / s.decode;
    return { promptTokens, firstS, answerS, totalS: firstS + answerS, prefill: s.prefill, decode: s.decode };
  }

  // Each generated token is one pass through steps 4-6.
  function loopRounds(generated) {
    if (!Number.isInteger(generated) || generated < 0) throw new Error('token 数必须是非负整数');
    return generated;
  }
  // The engine reads the prompt ids plus everything generated so far.
  const engineInput = (promptIds, generated) => promptIds + loopRounds(generated);

  const api = { SPEEDS, waitTimes, loopRounds, engineInput };
  root.VizMath = root.VizMath || {};
  root.VizMath.journey = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 02 widgets: softmax with temperature, FP32 overflow, inverse-CDF picking,
   and a counter-based teaching RNG. The RNG is a small integer hash, NOT Strata's Philox 4x32-10. */
(function (root) {
  'use strict';
  const F32_MAX = 3.4028234663852886e38;
  const F32_MAX_EXP_INPUT = Math.log(F32_MAX);   // about 88.72: exp() of anything larger overflows FP32

  const f32 = x => (Math.abs(x) > F32_MAX && Number.isFinite(x)) || x === Infinity ? Infinity : Math.fround(x);

  // Index of the largest value; equal values keep the lower index (Strata's greedy tie rule).
  function argmax(a) { let b = 0; for (let i = 1; i < a.length; i++) if (a[i] > a[b]) b = i; return b; }

  // logits -> probabilities. T <= 0 is the greedy branch: a one-hot on the argmax, no division by zero.
  // opts.stable: subtract the max first (default true). opts.f32: round every exp to FP32 to show overflow.
  function softmax(logits, T, opts = {}) {
    const stable = opts.stable !== false, use32 = !!opts.f32;
    if (!(T >= 0)) throw new Error('温度不能为负');
    if (T === 0) { const k = argmax(logits); return { probs: logits.map((_, i) => (i === k ? 1 : 0)), exps: [], scaled: [], greedy: true, overflow: false }; }
    const scaled = logits.map(z => z / T);
    const shift = stable ? Math.max(...scaled) : 0;
    const exps = scaled.map(s => (use32 ? f32(Math.exp(s - shift)) : Math.exp(s - shift)));
    const overflow = exps.some(e => e === Infinity);
    const sum = exps.reduce((a, b) => a + b, 0);
    return { probs: exps.map(e => e / sum), exps, scaled, shift, sum, greedy: false, overflow };
  }

  function cumulative(p) { let c = 0; return p.map(x => (c += x)); }

  // Inverse-CDF pick: the first index whose cumulative probability exceeds u; the last one if rounding leaves a gap.
  function pick(p, u) {
    if (!(u >= 0 && u < 1)) throw new Error('u 必须在 [0, 1) 之间');
    let c = 0;
    for (let i = 0; i < p.length; i++) { c += p[i]; if (u < c) return i; }
    return p.length - 1;
  }

  // Counter-based uniform in [0, 1) with 24 random bits: a pure function of (seed, counter).
  function uniform(seed, counter) {
    let h = Math.imul(seed >>> 0, 0x9e3779b1) ^ Math.imul((counter >>> 0) + 0x632be5ab, 0x85ebca6b);
    h ^= h >>> 16; h = Math.imul(h, 0x7feb352d);
    h ^= h >>> 15; h = Math.imul(h, 0x846ca68b);
    h ^= h >>> 16;
    return (h >>> 8) / 16777216;
  }

  const api = { F32_MAX, F32_MAX_EXP_INPUT, argmax, softmax, cumulative, pick, uniform };
  root.VizMath = root.VizMath || {};
  root.VizMath.sampling = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 03 widgets: dot products, matrix-vector products and strided addressing.
   The 3-D example mirrors the GDN state axes (i, h, j) of include/strata/kernels/gdn.hpp at a toy size. */
(function (root) {
  'use strict';
  function dot(a, b) {
    if (a.length !== b.length) throw new Error('两个向量长度不同，不能做点积');
    return a.reduce((s, x, k) => s + x * b[k], 0);
  }
  function matvec(W, x) { return W.map(row => dot(row, x)); }
  // X is a list of input columns; the result is the list of output columns.
  function matmulCols(W, X) { return X.map(x => matvec(W, x)); }
  // m x d weights applied to b inputs: multiply-adds, weights read once, uses per weight read.
  function cost(m, d, b) { return { macs: m * d * b, weights: m * d, reuse: b }; }

  // order lists the axes from slowest (outermost) to fastest (innermost); strides are in elements.
  function strides(shape, order) {
    const s = {};
    let step = 1;
    for (let k = order.length - 1; k >= 0; k--) { s[order[k]] = step; step *= shape[order[k]]; }
    return s;
  }
  function offset(index, shape, order) {
    const s = strides(shape, order);
    return order.reduce((sum, a) => {
      if (!(index[a] >= 0 && index[a] < shape[a])) throw new Error('坐标越界：' + a);
      return sum + index[a] * s[a];
    }, 0);
  }
  const elements = shape => Object.values(shape).reduce((a, b) => a * b, 1);

  const api = { dot, matvec, matmulCols, cost, strides, offset, elements };
  root.VizMath = root.VizMath || {};
  root.VizMath.tensor = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 04 widgets: FP32 / FP16 / BF16 bit patterns, symmetric uniform quantization,
   and the block formats named in Strata's headers (include/strata/artifact/dequant.hpp, kernels/quantize_act.hpp). */
(function (root) {
  'use strict';
  const buf = new DataView(new ArrayBuffer(4));
  function f32Bits(x) {
    buf.setFloat32(0, x);
    const u = buf.getUint32(0);
    return { u, sign: u >>> 31, exp: (u >>> 23) & 0xff, mant: u & 0x7fffff, value: buf.getFloat32(0) };
  }
  const fromU32 = u => { buf.setUint32(0, u >>> 0); return buf.getFloat32(0); };

  // Strata's bf16_from_f32: NaN passed through quieted; otherwise round to nearest even on bit 16.
  function bf16FromF32(x) {
    let i = f32Bits(x).u;
    if ((i & 0x7fffffff) >>> 0 > 0x7f800000) return ((i >>> 16) | 64) & 0xffff;
    i = ((i + ((i >>> 16) & 1) + 0x7fff) & 0xffff0000) >>> 0;
    return i >>> 16;
  }
  const f32FromBf16 = h => fromU32((h & 0xffff) << 16);

  // IEEE binary16 with round to nearest even, overflow to infinity, gradual underflow.
  function f16FromF32(x) {
    const v = f32Bits(x).value, sign = (v < 0 || Object.is(v, -0)) ? 0x8000 : 0, a = Math.abs(v);
    if (Number.isNaN(v)) return 0x7e00;
    if (a === Infinity) return sign | 0x7c00;
    if (a === 0) return sign;
    let e = Math.floor(Math.log2(a));
    if (2 ** e > a) e--; else if (2 ** (e + 1) <= a) e++;
    if (e < -14) {                                  // subnormal: multiples of 2^-24
      const q = rne(a / 2 ** -24);
      return sign | q;                               // q == 1024 becomes the smallest normal, which is the right bits
    }
    let mant = rne((a / 2 ** e - 1) * 1024);
    if (mant === 1024) { mant = 0; e++; }
    if (e > 15) return sign | 0x7c00;
    return sign | ((e + 15) << 10) | mant;
  }
  function f32FromF16(h) {
    const s = h & 0x8000 ? -1 : 1, e = (h >>> 10) & 0x1f, m = h & 0x3ff;
    if (e === 0) return s * m * 2 ** -24;
    if (e === 31) return m ? NaN : s * Infinity;
    return s * (1 + m / 1024) * 2 ** (e - 15);
  }
  function rne(v) { const f = Math.floor(v), d = v - f; return d > 0.5 || (d === 0.5 && f % 2 === 1) ? f + 1 : f; }

  const FLOATS = { fp32: { e: 8, m: 23 }, fp16: { e: 5, m: 10 }, bf16: { e: 8, m: 7 } };
  function storeAll(x) {
    const x32 = f32Bits(x).value;
    const pack = (bits, value, width) => ({ bits, width, value, rel: x32 === 0 ? 0 : Math.abs(value - x32) / Math.abs(x32) });
    const h = f16FromF32(x32), b = bf16FromF32(x32);
    return { x32, fp32: pack(f32Bits(x32).u, x32, 32), fp16: pack(h, f32FromF16(h), 16), bf16: pack(b, f32FromBf16(b), 16) };
  }
  const bitString = (bits, width) => (bits >>> 0).toString(2).padStart(width, '0');

  // Symmetric uniform quantizer: Q = 2^(b-1) - 1, s = max|x| / Q, q = clip(round(x / s)), x^ = s q.
  function quantize(x, b) {
    if (!Number.isInteger(b) || b < 2 || b > 8) throw new Error('位数必须是 2 到 8 的整数');
    const Q = 2 ** (b - 1) - 1, a = Math.max(...x.map(Math.abs)), s = a > 0 ? a / Q : 1;
    const q = x.map(v => { const r = Math.sign(v) * Math.round(Math.abs(v) / s); return Math.max(-Q, Math.min(Q, r)) + 0; });
    const xhat = q.map(c => c * s), err = x.map((v, i) => v - xhat[i]);
    return { Q, a, s, q, xhat, mse: err.reduce((t, e) => t + e * e, 0) / x.length, maxErr: Math.max(...err.map(Math.abs)) };
  }
  // Split into groups of g, each with its own scale.
  function quantizeGroups(x, b, g) {
    const parts = [];
    for (let i = 0; i < x.length; i += g) parts.push(quantize(x.slice(i, i + g), b));
    const q = parts.flatMap(p => p.q), xhat = parts.flatMap(p => p.xhat);
    const mse = x.reduce((t, v, i) => t + (v - xhat[i]) ** 2, 0) / x.length;
    return { parts, q, xhat, mse, maxErr: Math.max(...x.map((v, i) => Math.abs(v - xhat[i]))), zeroed: q.filter((c, i) => c === 0 && x[i] !== 0).length };
  }
  const bitsPerWeight = (b, g, scaleBits) => b + scaleBits / g;

  // A teaching block of 16 weights, and the same block with one outlier.
  const BLOCK = [0.12, -0.35, 0.08, 0.41, -0.22, 0.05, -0.47, 0.30, -0.09, 0.26, -0.31, 0.17, 0.44, -0.14, 0.02, -0.38];
  const OUTLIER_INDEX = 6, OUTLIER = -2.8;
  const withOutlier = x => x.map((v, i) => (i === OUTLIER_INDEX ? OUTLIER : v));

  // Block formats: bytes per block and weights per block.
  const FORMATS = [
    { name: 'Q2_0', bytes: 18, n: 64 },
    { name: 'Q4_0', bytes: 18, n: 32 },
    { name: 'Q8_0', bytes: 34, n: 32 },
    { name: 'Q8_K', bytes: 292, n: 256 },
  ];
  const formatBits = f => f.bytes * 8 / f.n;
  const q2Decode = (code, d) => (code - 1) * d;     // code {0,1,2,3} -> {-1,0,+1,+2} * d
  const EXPERT_PARAMS = 3 * 2560 * 640;

  const api = { f32Bits, bf16FromF32, f32FromBf16, f16FromF32, f32FromF16, FLOATS, storeAll, bitString, quantize, quantizeGroups, bitsPerWeight, BLOCK, OUTLIER_INDEX, OUTLIER, withOutlier, FORMATS, formatBits, q2Decode, EXPERT_PARAMS };
  root.VizMath = root.VizMath || {};
  root.VizMath.quant = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 05 widgets: roofline bounds, arithmetic intensity, latency + bandwidth,
   Amdahl's law. Hardware numbers in the widgets are inputs and teaching assumptions, not measurements. */
(function (root) {
  'use strict';
  const ridge = (P, B) => P / B;
  // P: peak FLOP/s, B: bytes/s across the link in question, I: FLOP per byte across that link.
  function roofline(P, B, I) {
    if (!(I > 0) || !(P > 0) || !(B > 0)) throw new Error('算力、带宽和算术强度都必须大于零');
    const mem = B * I;
    return { perf: Math.min(P, mem), bound: mem < P ? 'memory' : 'compute', ridge: ridge(P, B) };
  }
  const lowerBound = (F, D, P, B) => Math.max(F / P, D / B);
  // A GEMV does 2 FLOP (multiply + add) per weight per input; weights dominate the bytes.
  const intensity = (b, bytesPerWeight) => 2 * b / bytesPerWeight;
  function layerExample(nWeights, bytesPerWeight, b) {
    const flops = 2 * nWeights * b, bytes = nWeights * bytesPerWeight;
    return { flops, bytes, I: flops / bytes };
  }
  function transfer(latencyS, bytes, bandwidth) {
    const seconds = latencyS + bytes / bandwidth;
    return { seconds, latencyShare: latencyS / seconds };
  }
  // Fraction f of the time sped up s times; s may be Infinity.
  function amdahl(f, s) {
    if (!(f >= 0 && f <= 1) || !(s >= 1)) throw new Error('f 必须在 0 到 1 之间，s 必须不小于 1');
    return 1 / ((1 - f) + (s === Infinity ? 0 : f / s));
  }
  const serial = ts => ts.reduce((a, b) => a + b, 0);
  const parallel = (ts, join) => Math.max(...ts) + join;

  const api = { ridge, roofline, lowerBound, intensity, layerExample, transfer, amdahl, serial, parallel };
  root.VizMath = root.VizMath || {};
  root.VizMath.roofline = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 06 widgets. Teaching models, not Strata's loader.
   checkRange mirrors the two ways to write a bounds check; payloadBytes mirrors
   tensor_payload_bytes in include/strata/artifact/gguf_reader.hpp at the pinned commit. */
(function (root) {
  'use strict';
  const U64_MAX = (1n << 64n) - 1n;

  // Is [o, o+n) inside a file of F bytes, when every number is a `bits`-bit unsigned integer?
  // naive: the sum o+n is computed in `bits` bits and may wrap. safe: o <= F && n <= F - o.
  function checkRange(F, o, n, bits) {
    if (!Number.isInteger(bits) || bits < 2 || bits > 32) throw new Error('bits 必须是 2 到 32 之间的整数');
    const max = 2 ** bits;
    for (const v of [F, o, n]) if (!Number.isInteger(v) || v < 0 || v >= max) throw new Error('数值超出 ' + bits + ' 位无符号整数的范围');
    const trueSum = o + n;
    const naiveSum = trueSum % max;
    return {
      trueSum, naiveSum,
      wrapped: trueSum >= max,
      naiveOk: naiveSum <= F,
      safeOk: o <= F && n <= F - o,
      truth: trueSum <= F,
      room: o <= F ? F - o : null,
    };
  }

  // Bytes of a tensor from its shape and block geometry; 0 for an empty shape, a zero dimension,
  // a row that is not whole blocks, or a count that would overflow 64 bits.
  function payloadBytes(shape, elemsPerBlock, bytesPerBlock) {
    if (!Array.isArray(shape) || shape.length === 0) return 0;
    const be = BigInt(elemsPerBlock), bb = BigInt(bytesPerBlock);
    if (BigInt(shape[0]) % be !== 0n) return 0;
    let elements = 1n;
    for (const d0 of shape) {
      const d = BigInt(d0);
      if (d === 0n || elements > U64_MAX / d) return 0;
      elements *= d;
    }
    const blocks = elements / be;
    if (blocks > U64_MAX / bb) return 0;
    return Number(blocks * bb);
  }

  // Least-recently-used page cache over an access list. Returns per-access steps and totals.
  function simulatePages(accesses, capacity) {
    if (!Number.isInteger(capacity) || capacity < 1) throw new Error('缓存容量至少是 1 页');
    const cache = [];                       // most recently used last
    const steps = [];
    let hits = 0, faults = 0;
    for (const page of accesses) {
      const at = cache.indexOf(page);
      let evicted = null, hit = at >= 0;
      if (hit) { cache.splice(at, 1); hits++; }
      else { faults++; if (cache.length >= capacity) evicted = cache.shift(); }
      cache.push(page);
      steps.push({ page, hit, evicted, resident: cache.slice() });
    }
    return { steps, hits, faults, hitRate: accesses.length ? hits / accesses.length : 0 };
  }

  // Milliseconds to move `bytes` at `gbps` gigabytes per second (decimal units).
  function transferMs(bytes, gbps) {
    if (!(gbps > 0) || !(bytes >= 0)) throw new Error('带宽必须大于零');
    return bytes / (gbps * 1e9) * 1000;
  }

  const api = { checkRange, payloadBytes, simulatePages, transferMs };
  root.VizMath = root.VizMath || {};
  root.VizMath.loader = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 07 widgets. Teaching models, not Strata kernels.
   Layer split from include/strata/core/layout.hpp; the gated-residual write follows
   include/strata/kernels/gr.hpp (`w[c] = 2*sigmoid(inject[c]/hc)`) at the pinned commit. */
(function (root) {
  'use strict';
  const LAYERS = 48, QSA_INTERVAL = 4, HC = 4;

  function isQsa(layer) {
    if (!Number.isInteger(layer) || layer < 0 || layer >= LAYERS) throw new Error('层号必须是 0 到 47 之间的整数');
    return layer % QSA_INTERVAL === QSA_INTERVAL - 1;
  }
  function qsaLayers(n) { const out = []; for (let l = 0; l < n; l++) if (l % QSA_INTERVAL === QSA_INTERVAL - 1) out.push(l); return out; }

  const sumSq = x => x.reduce((a, v) => a + v * v, 0);
  // x / sqrt(sum(x^2) + eps): the GDN q/k norm.
  function l2norm(x, eps) { const d = Math.sqrt(sumSq(x) + eps); return x.map(v => (d > 0 ? v / d : 0)); }
  // x / sqrt(mean(x^2) + eps): RMSNorm without the learned gain.
  function rmsnorm(x, eps) { const d = Math.sqrt(sumSq(x) / x.length + eps); return x.map(v => (d > 0 ? v / d : 0)); }
  // The wrong placement, for comparison: x / (sqrt(mean(x^2)) + eps).
  function rmsnormEpsOutside(x, eps) { const d = Math.sqrt(sumSq(x) / x.length) + eps; return x.map(v => (d > 0 ? v / d : 0)); }

  const sigmoid = z => 1 / (1 + Math.exp(-z));
  const silu = z => z * sigmoid(z);
  const relu = z => (z > 0 ? z : 0);

  // Weight of one residual stream when the block output is written back.
  const grGate = (inject, hc = HC) => 2 * sigmoid(inject / hc);
  // R[c][i] + out[i] * w[c]: the same block output goes to every stream, only the weight differs.
  function grWrite(R, out, inject, hc = HC) {
    return R.map((row, c) => { const w = grGate(inject[c], hc); return row.map((v, i) => v + out[i] * w); });
  }

  // sum_j w[j] * parts[j]
  function combine(parts, weights) {
    if (parts.length !== weights.length) throw new Error('专家输出和权重的个数必须相同');
    const out = new Array(parts[0].length).fill(0);
    parts.forEach((p, j) => p.forEach((v, i) => { out[i] += weights[j] * v; }));
    return out;
  }

  const api = { LAYERS, HC, isQsa, qsaLayers, l2norm, rmsnorm, rmsnormEpsOutside, sigmoid, silu, relu, grGate, grWrite, combine };
  root.VizMath = root.VizMath || {};
  root.VizMath.layer = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 08 widgets. Teaching models, not Strata kernels.
   Head counts and the 2,051-cell selection width come from include/strata/core/layout.hpp and
   include/strata/kernels/qsa.hpp at the pinned commit. */
(function (root) {
  'use strict';
  const N_HEAD = 24, N_KV = 2, HEAD_DIM = 256, QSA_LAYERS = 12;
  const IDX_TOP_K = 2048, IDX_BLOCK = 4, WIDTH = IDX_TOP_K + IDX_BLOCK - 1;   // 2051

  const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);

  function softmax(xs) {
    const mx = Math.max(...xs);
    const ex = xs.map(x => Math.exp(x - mx));
    const sum = ex.reduce((a, b) => a + b, 0);
    return ex.map(x => x / sum);
  }

  // Scaled dot-product attention for one query: scores q.k, divided by sqrt(d), softmax, weighted sum of values.
  function attend(q, keys, values) {
    if (keys.length !== values.length || keys.length === 0) throw new Error('键和值的个数必须相同且不为 0');
    const d = q.length, scale = 1 / Math.sqrt(d);
    const scores = keys.map(k => dot(q, k));
    const scaled = scores.map(s => s * scale);
    const weights = softmax(scaled);
    const out = new Array(values[0].length).fill(0);
    values.forEach((v, j) => v.forEach((x, i) => { out[i] += weights[j] * x; }));
    return { scores, scaled, weights, out };
  }

  // Query-key pairs when every one of n tokens attends to itself and everything before it.
  const causalPairs = n => n * (n + 1) / 2;
  const qsaWidth = nkv => Math.min(nkv, WIDTH);
  // Pairs when query t attends to at most WIDTH selected cells.
  function sparsePairs(n) { return n <= WIDTH ? causalPairs(n) : causalPairs(WIDTH) + (n - WIDTH) * WIDTH; }

  function kvBytesPerToken(o = {}) {
    const layers = o.layers ?? QSA_LAYERS, kvHeads = o.kvHeads ?? N_KV, headDim = o.headDim ?? HEAD_DIM, bytes = o.bytes ?? 2;
    return layers * kvHeads * headDim * 2 * bytes;   // the 2 is K and V
  }
  const kvBytes = (tokens, o) => tokens * kvBytesPerToken(o);

  function qToKv(q, nHead = N_HEAD, nKv = N_KV) {
    if (!Number.isInteger(q) || q < 0 || q >= nHead) throw new Error('查询头编号超出范围');
    return Math.floor(q / (nHead / nKv));
  }
  const qToKvModulo = (q, nKv = N_KV) => q % nKv;

  const api = { N_HEAD, N_KV, HEAD_DIM, QSA_LAYERS, WIDTH, IDX_BLOCK, dot, softmax, attend, causalPairs, qsaWidth, sparsePairs, kvBytesPerToken, kvBytes, qToKv, qToKvModulo };
  root.VizMath = root.VizMath || {};
  root.VizMath.attention = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 09 widgets. Teaching models, not Strata kernels.
   The order (decay, predict, delta, rank-one write, read) follows include/strata/kernels/gdn.hpp;
   the sizes follow include/strata/core/layout.hpp and gdn_state_floats in src/core/session.cpp. */
(function (root) {
  'use strict';
  const S_DIM = 128, H_V = 48, CONV_CH = 10240, D_CONV = 4, GDN_LAYERS = 36;

  // outer(k, v)[i][j] = k[i] * v[j]
  const outer = (k, v) => k.map(ki => v.map(vj => ki * vj));
  // read(S, q)[j] = sum_i S[i][j] * q[i], i.e. S^T q
  const read = (S, q) => S[0].map((_, j) => S.reduce((a, row, i) => a + row[j] * q[i], 0));
  const scale = (S, a) => S.map(row => row.map(x => x * a));

  // One gated delta-rule step: decay, predict, correct, write.
  function deltaStep(S, k, v, beta, alpha) {
    if (k.length !== S.length || v.length !== S[0].length) throw new Error('键、值的长度要和状态矩阵对上');
    const Sbar = scale(S, alpha);
    const vhat = read(Sbar, k);
    const delta = v.map((x, j) => beta * (x - vhat[j]));
    const next = Sbar.map((row, i) => row.map((x, j) => x + k[i] * delta[j]));
    return { Sbar, vhat, delta, S: next };
  }
  // The plain additive write, for comparison: decay, then add k v^T.
  function hebbStep(S, k, v, alpha) {
    const Sbar = scale(S, alpha);
    return Sbar.map((row, i) => row.map((x, j) => x + k[i] * v[j]));
  }

  // The same step with every quantity a single number. `order` is 'decay-first' (the contract) or 'write-first'.
  function scalarStep({ S, alpha, k, v, beta, q }, order) {
    if (order === 'decay-first') {
      const Sbar = alpha * S, vhat = Sbar * k, delta = beta * (v - vhat), S2 = Sbar + k * delta;
      return { Sbar, vhat, delta, S: S2, o: S2 * q };
    }
    if (order === 'write-first') {
      const vhat = S * k, delta = beta * (v - vhat), Sw = S + k * delta, S2 = alpha * Sw;
      return { vhat, delta, Sw, S: S2, o: S2 * q };
    }
    throw new Error('order 只能是 decay-first 或 write-first');
  }

  const stateBytesPerLayer = () => S_DIM * H_V * S_DIM * 4;
  const convBytesPerLayer = () => CONV_CH * (D_CONV - 1) * 4;
  const gdnBytesTotal = () => GDN_LAYERS * (stateBytesPerLayer() + convBytesPerLayer());

  const api = { S_DIM, H_V, GDN_LAYERS, outer, read, deltaStep, hebbStep, scalarStep, stateBytesPerLayer, convBytesPerLayer, gdnBytesTotal };
  root.VizMath = root.VizMath || {};
  root.VizMath.gdn = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 10 widgets. Teaching model, not a Strata kernel.
   Geometry from include/strata/core/layout.hpp, session.hpp and expert_source.hpp at the pinned commit. */
(function (root) {
  'use strict';
  const LAYERS = 48, EXPERTS = 512, EXPERT_PARAMS = 3 * 2560 * 640, EXPERT_BYTES = 1382400;
  const OTHER_PARAMS = 4.2e9;   // 125e9 (README) minus all routed experts, rounded: a teaching estimate
  const TOTAL_PARAMS = 125e9;

  function moeStats(k) {
    if (!Number.isInteger(k) || k < 1 || k > EXPERTS) throw new Error('k 必须是 1 到 512 之间的整数');
    const picks = LAYERS * k, expertParams = picks * EXPERT_PARAMS, params = expertParams + OTHER_PARAMS;
    return { picks, expertParams, params, ratio: params / TOTAL_PARAMS, bytes: picks * EXPERT_BYTES };
  }

  // Indices of the k largest scores, highest first; equal scores keep the lower index first.
  function topK(scores, k) {
    if (!Number.isInteger(k) || k < 1) throw new Error('k 必须是正整数');
    return [...scores.keys()].sort((a, b) => scores[b] - scores[a] || a - b).slice(0, k);
  }

  // Softmax over the picked scores, rescaled to a fixed spread so the bars differ visibly.
  function routeWeights(picked) {
    const hi = Math.max(...picked), lo = Math.min(...picked);
    const ex = picked.map(s => Math.exp(hi > lo ? (s - lo) / (hi - lo) * 2.2 : 0));
    const sum = ex.reduce((a, b) => a + b, 0);
    return ex.map(x => x / sum);
  }

  // Time to move `mb` megabytes at `gbps` gigabytes per second (decimal units).
  function transfer(mb, gbps) {
    if (!(gbps > 0) || !(mb >= 0)) throw new Error('带宽必须大于零');
    const ms = mb / gbps;
    return { ms, maxTokensPerSecond: Math.floor(1000 / ms) };
  }

  const api = { LAYERS, EXPERTS, EXPERT_PARAMS, EXPERT_BYTES, OTHER_PARAMS, TOTAL_PARAMS, moeStats, topK, routeWeights, transfer };
  root.VizMath = root.VizMath || {};
  root.VizMath.moe = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 11 widgets. Teaching model, not the Strata reader.
   Geometry from include/strata/kernels/ngram.hpp, include/strata/ngram/ple_reader.hpp and
   src/ngram/ple_reader.cpp at the pinned commit. The toy hash keeps the upstream rules
   (multiply, XOR, modulo per head, EOS cut) but uses small numbers so the arithmetic is readable. */
(function (root) {
  'use strict';
  const ROW_BYTES = 90, PAGE = 4096, HEAD_DIM = 160, ROWS_PER_TOKEN = 16, TABLE_ROWS = 320001536;
  const CACHE_ROWS = 1 << 20, WAYS = 8;

  const tableBytes = () => TABLE_ROWS * ROW_BYTES;

  // The read a row needs, as src/ngram/ple_reader.cpp computes it: aligned start, one or two pages.
  function pagesForRow(at, rb = ROW_BYTES, page = PAGE) {
    const first = Math.floor(at / page) * page;
    const length = Math.floor((at + rb - 1) / page) * page - first + page;
    return { first, length, pages: length / page };
  }

  const gcd = (a, b) => (b ? gcd(b, a % b) : a);
  // Share of rows that straddle a page boundary, counted exactly over one period of row offsets.
  function straddleFraction(rb = ROW_BYTES, page = PAGE, tableOffset = 0) {
    const period = page / gcd(rb, page);
    let straddling = 0;
    for (let r = 0; r < period; r++) if (pagesForRow(tableOffset + r * rb, rb, page).pages === 2) straddling++;
    return { period, straddling, fraction: straddling / period };
  }

  // One token's SSD traffic: `hits` rows come from the row cache, the rest cost a page each (two if straddling).
  function tokenRead(rows = ROWS_PER_TOKEN, hits = 0, straddling = 0) {
    const misses = Math.max(0, rows - hits);
    const pages = misses ? misses + straddling : 0;
    const read = pages * PAGE;
    return { misses, pages, read, useful: rows * ROW_BYTES, amplification: misses ? read / (misses * ROW_BYTES) : 0 };
  }

  /* ---------- toy n-gram hash ---------- */
  const TOY = {
    HEADS: 4,                       // per n-gram size; Strata uses 8
    EOS: 2,
    mult: [31, 17, 7],              // Strata: three 14-digit multipliers
    mods: [13, 17, 19, 23, 11, 29, 31, 37],   // Strata: about 20 million rows per head, none a power of two
    ids: { eos: 2, i: 5, you: 7, like: 11, eat: 13, fish: 19, cat: 23, dog: 29 },
  };
  TOY.offsets = TOY.mods.map((_, h) => TOY.mods.slice(0, h).reduce((a, b) => a + b, 0));
  TOY.rows = TOY.mods.reduce((a, b) => a + b, 0);

  // mixed = ctx[0]*m[0] XOR ctx[1]*m[1] XOR ...
  function toyMixed(ctx, mult) {
    let x = ctx[0] * mult[0];
    for (let j = 1; j < ctx.length; j++) x ^= ctx[j] * mult[j];
    return x >>> 0;
  }

  // prev: the two tokens before `token`, OLDEST FIRST, -1 where there is none (session.hpp's ple_prev).
  function toyRows(token, prev) {
    const ctx = [token];
    let cut = false;
    for (let s = 1; s <= 2; s++) {
      const t = cut ? -1 : prev[2 - s];
      cut = cut || t < 0 || t === TOY.EOS;
      ctx.push(cut ? TOY.EOS : t);
    }
    const mixed = [toyMixed(ctx.slice(0, 2), TOY.mult), toyMixed(ctx, TOY.mult)];
    const rows = [];
    for (let n = 0; n < 2; n++) for (let g = 0; g < TOY.HEADS; g++) {
      const h = n * TOY.HEADS + g;
      rows.push(mixed[n] % TOY.mods[h] + TOY.offsets[h]);
    }
    return { ctx, mixed, rows };
  }

  /* ---------- set-associative cache ---------- */
  // policy 'rr': one replacement pointer per set (Strata's RowCache); 'lru': least recently used.
  // The set index is key % sets here; Strata hashes the row id first (mix), which the toy leaves out.
  function makeCache({ sets, ways, policy }) {
    if (!(Number.isInteger(sets) && sets > 0 && Number.isInteger(ways) && ways > 0)) throw new Error('sets 和 ways 必须是正整数');
    if (policy !== 'rr' && policy !== 'lru') throw new Error('未知策略 ' + policy);
    const keys = new Array(sets * ways).fill(null), stamp = new Array(sets * ways).fill(-1), next = new Array(sets).fill(0);
    let clock = 0;
    function access(key) {
      const s = ((key % sets) + sets) % sets;
      clock++;
      for (let w = 0; w < ways; w++) if (keys[s * ways + w] === key) { stamp[s * ways + w] = clock; return { hit: true, set: s, way: w, evicted: null }; }
      let w;
      if (policy === 'rr') { w = next[s]; next[s] = (w + 1) % ways; }
      else {
        w = 0;
        for (let i = 0; i < ways; i++) {
          if (keys[s * ways + i] === null) { w = i; break; }
          if (stamp[s * ways + i] < stamp[s * ways + w]) w = i;
        }
      }
      const evicted = keys[s * ways + w];
      keys[s * ways + w] = key; stamp[s * ways + w] = clock;
      return { hit: false, set: s, way: w, evicted };
    }
    return { sets, ways, policy, keys, next, access };
  }

  function runTrace(cache, trace) {
    let hits = 0;
    for (const k of trace) if (cache.access(k).hit) hits++;
    return { hits, misses: trace.length - hits, rate: trace.length ? hits / trace.length : 0 };
  }

  // Nine odd keys, four rounds: all land in set 1 of a 2-set cache.
  function conflictTrace() {
    const t = [];
    for (let r = 0; r < 4; r++) for (let k = 1; k <= 17; k += 2) t.push(k);
    return t;
  }

  // Small deterministic generator (mulberry32) so a trace replays identically.
  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  // 48 accesses: 80% from six hot rows, 20% from 24 cold rows.
  function hotTrace(seed = 7) {
    const r = rng(seed), t = [];
    for (let i = 0; i < 48; i++) t.push(r() < 0.8 ? 1 + Math.floor(r() * 6) : 7 + Math.floor(r() * 24));
    return t;
  }

  const api = { ROW_BYTES, PAGE, HEAD_DIM, ROWS_PER_TOKEN, TABLE_ROWS, CACHE_ROWS, WAYS, tableBytes, pagesForRow, straddleFraction, tokenRead, TOY, toyMixed, toyRows, makeCache, runTrace, conflictTrace, hotTrace, rng };
  root.VizMath = root.VizMath || {};
  root.VizMath.ple = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 12 widgets. A teaching model of ONE layer's expert cache.
   The 'decay' policy follows the adaptive tier in src/program/generate.cpp at the pinned commit
   (decayed routing counts, candidates need a count of at least 2, a swap needs a lead of 1.5,
   counts multiplied by 0.7 after each adaptation, residency changes only at adaptation steps).
   Trace sizes (24 experts, 4 per token, 6 slots) are teaching values, not Strata's 512 / 10. */
(function (root) {
  'use strict';
  const DEFAULTS = { n: 24, k: 4, tokens: 60, cap: 6, shiftAt: 30, every: 4, decay: 0.7, minCount: 2, margin: 1.5, maxSwaps: 6 };
  const HOT_A = [2, 5, 7, 11, 16, 20], HOT_B = [1, 9, 13, 14, 18, 22];

  const check01 = h => { if (!(h >= 0 && h <= 1)) throw new Error('命中率必须在 0 到 1 之间'); };
  const expectedHits = (h, k) => { check01(h); return h * k; };
  // Chance that all k experts of a layer hit, if each hit independently with probability h.
  const layerAllHit = (h, k) => { check01(h); return Math.pow(h, k); };
  const halfLife = d => { if (!(d > 0 && d < 1)) throw new Error('衰减系数必须在 0 和 1 之间'); return Math.log(0.5) / Math.log(d); };
  const countSum = d => 1 / (1 - d);

  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  // Each token routes k distinct experts, weighted: the current topic's hot experts weigh 8, the rest 1.
  // burst: three tokens in topic A that route only rare experts (a quoted passage in another language, say).
  function makeTrace({ seed = 3, burst = false } = {}) {
    const { n, k, tokens, shiftAt } = DEFAULTS, r = rng(seed), out = [];
    const rare = [...Array(n).keys()].filter(e => !HOT_A.includes(e) && !HOT_B.includes(e));
    const burstAt = burst ? 18 : -1;
    for (let t = 0; t < tokens; t++) {
      if (burst && t >= burstAt && t < burstAt + 3) { out.push(rare.slice((t - burstAt) * k, (t - burstAt + 1) * k)); continue; }
      const hot = t < shiftAt ? HOT_A : HOT_B, pick = [];
      const w = [...Array(n).keys()].map(e => (hot.includes(e) ? 8 : 1));
      for (let j = 0; j < k; j++) {
        const total = w.reduce((a, b) => a + b, 0);
        let x = r() * total, e = 0;
        while (x >= w[e]) { x -= w[e]; e++; }
        pick.push(e); w[e] = 0;
      }
      out.push(pick);
    }
    return { tokens: out, shiftAt, burstAt, hotA: HOT_A, hotB: HOT_B };
  }

  function makePolicy(kind, opts = {}) {
    const o = { ...DEFAULTS, ...opts };
    const res = new Set(), last = new Map(), count = new Map();
    let clock = 0, tokens = 0, swaps = [];
    const c = e => count.get(e) || 0;
    if (kind === 'lru' || kind === 'lfu') {
      return {
        kind, resident: () => res, count: c,
        token(ids) {
          let hits = 0; swaps = [];
          for (const e of ids) {
            clock++; count.set(e, c(e) + 1);
            if (res.has(e)) { hits++; last.set(e, clock); continue; }
            if (res.size >= o.cap) {
              let victim = null;
              for (const r of res) {
                if (victim === null) { victim = r; continue; }
                const better = kind === 'lru' ? last.get(r) < last.get(victim)
                  : c(r) < c(victim) || (c(r) === c(victim) && last.get(r) < last.get(victim));
                if (better) victim = r;
              }
              res.delete(victim); swaps.push([e, victim]);
            } else swaps.push([e, null]);
            res.add(e); last.set(e, clock);
          }
          return { hits, swaps };
        },
      };
    }
    if (kind === 'decay') {
      function adapt() {
        const cand = [], vict = [];
        for (const [e, u] of count) if (!res.has(e) && u >= o.minCount) cand.push([u, e]);
        for (const e of res) vict.push([c(e), e]);
        cand.sort((a, b) => b[0] - a[0] || a[1] - b[1]);
        vict.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
        const done = [];
        let ci = 0;
        while (res.size < o.cap && ci < cand.length && done.length < o.maxSwaps) { res.add(cand[ci][1]); done.push([cand[ci][1], null]); ci++; }
        for (let vi = 0; ci < cand.length && vi < vict.length && done.length < o.maxSwaps; ci++, vi++) {
          if (cand[ci][0] < vict[vi][0] + o.margin) break;
          res.delete(vict[vi][1]); res.add(cand[ci][1]); done.push([cand[ci][1], vict[vi][1]]);
        }
        for (const [e, u] of count) count.set(e, u * o.decay);
        return done;
      }
      return {
        kind, resident: () => res, count: c,
        token(ids) {
          let hits = 0;
          for (const e of ids) { if (res.has(e)) hits++; count.set(e, c(e) + 1); }
          tokens++;
          swaps = tokens % o.every === 0 ? adapt() : null;
          return { hits, swaps, adapted: swaps !== null };
        },
      };
    }
    throw new Error('未知策略 ' + kind);
  }

  function race(trace, opts = {}) {
    const out = {};
    for (const kind of ['lru', 'lfu', 'decay']) {
      const p = makePolicy(kind, opts), perToken = [];
      for (const t of trace.tokens) perToken.push(p.token(t).hits);
      const hits = perToken.reduce((a, b) => a + b, 0);
      out[kind] = { hits, perToken, rate: hits / (trace.tokens.length * DEFAULTS.k) };
    }
    return out;
  }

  // One swap of expert #112 into slot 5 (held by #331). bug = mark #112 resident before its bytes land.
  function swapTimeline(bug) {
    const steps = [];
    const push = (key, table331, table112, copied, reads112) => {
      const who112 = table112 >= 0 ? 'gpu' : 'cpu';
      steps.push({ key, table331, table112, copied, reads112, who112, correct: !reads112 || who112 === 'cpu' || copied === 1 });
    };
    push('init', 5, -1, 0, false);
    push('decide', 5, -1, 0, false);
    push('unmap', -1, bug ? 5 : -1, 0, false);
    push('copy', -1, bug ? 5 : -1, 0.5, true);
    push('event', -1, bug ? 5 : -1, 1, false);
    push('map', -1, 5, 1, true);
    return steps;
  }

  const api = { DEFAULTS, HOT_A, HOT_B, expectedHits, layerAllHit, halfLife, countSum, rng, makeTrace, makePolicy, race, swapTimeline };
  root.VizMath = root.VizMath || {};
  root.VizMath.cache = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 13 widgets. A teaching model of one decode layer, not a Strata measurement.
   Expert size 1,382,400 B (expert_source.hpp); ~40 GB/s CPU expert streaming (expert_cache.hpp);
   672 GB/s VRAM and 63 GB/s PCIe 5.0 x16 are theoretical peaks. PRE_MS, POST_MS and SHARED_MS are
   teaching assumptions. The two branches are assumed independent (no shared DRAM), which real machines are not. */
(function (root) {
  'use strict';
  const K = 10, LAYERS = 48, EXPERT_MB = 1.3824;
  const CPU_GBPS = 40, VRAM_GBPS = 672, PCIE_GBPS = 63;
  const PRE_MS = 0.25, POST_MS = 0.05, SHARED_MS = 0.01;

  // MB / (GB/s) = ms
  function expertMs(gbps) { if (!(gbps > 0)) throw new Error('带宽必须大于零'); return EXPERT_MB / gbps; }

  // h: share of the k experts already in VRAM; f: share of the misses the GPU reads over PCIe.
  function layer({ h, f = 0, overlap = true }) {
    if (!(h >= 0 && h <= 1) || !(f >= 0 && f <= 1)) throw new Error('h 和 f 必须在 0 到 1 之间');
    const hits = K * h, misses = K - hits, pcieN = misses * f, cpuN = misses - pcieN;
    const cpuMs = cpuN * expertMs(CPU_GBPS);
    const gpuMs = SHARED_MS + hits * expertMs(VRAM_GBPS) + pcieN * expertMs(PCIE_GBPS);
    const moeMs = overlap ? Math.max(cpuMs, gpuMs) : cpuMs + gpuMs;
    const totalMs = PRE_MS + moeMs + POST_MS;
    return { hits, misses, pcieN, cpuN, cpuMs, gpuMs, moeMs, totalMs, tokenMs: LAYERS * totalMs, critical: cpuMs >= gpuMs ? 'cpu' : 'gpu' };
  }

  // The PCIe share that makes the two branches finish together (clamped to [0, 1]).
  function bestShare(h) {
    const m = K * (1 - h);
    if (m <= 0) return 0;
    const c = expertMs(CPU_GBPS), p = expertMs(PCIE_GBPS), g0 = SHARED_MS + K * h * expertMs(VRAM_GBPS);
    return Math.min(1, Math.max(0, (m * c - g0) / (m * (c + p))));
  }

  // Two independent branches with effective rates Bc and Bp: f = Bp / (Bc + Bp).
  const splitFormula = (bc, bp) => bp / (bc + bp);

  // Instruction steps to process n elements.
  function steps(n, mode, lanes = 16) {
    if (mode === 'simd') return Math.ceil(n / lanes);
    if (mode === 'scalar' || mode === 'chain') return n;
    throw new Error('未知模式 ' + mode);
  }

  // Sixteen small numbers: an element-wise sum (independent) and a running sum (each step needs the last).
  function simdDemo() {
    const a = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5, 8, 9, 7, 9, 3], b = [2, 7, 1, 8, 2, 8, 1, 8, 2, 8, 4, 5, 9, 0, 4, 5];
    const sum = a.map((x, i) => x + b[i]), chain = [];
    a.forEach((x, i) => chain.push(i ? chain[i - 1] + x : x));
    return { a, b, sum, chain };
  }

  const api = { K, LAYERS, EXPERT_MB, CPU_GBPS, VRAM_GBPS, PCIE_GBPS, PRE_MS, POST_MS, SHARED_MS, expertMs, layer, bestShare, splitFormula, steps, simdDemo };
  root.VizMath = root.VizMath || {};
  root.VizMath.hetero = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 14 widgets. Teaching models of a copy/compute pipeline and of DMA into
   pageable memory. Times are teaching values; the pipeline bound is the textbook formula. */
(function (root) {
  'use strict';

  // n chunks flow through `buffers` staging buffers: a copy engine fills buffer i % buffers, then compute reads it.
  // wait = the copy into a buffer waits until the previous reader of that buffer has finished (the "used" signal).
  function doubleBuffer({ n, copyMs, computeMs, buffers, wait }) {
    if (!(Number.isInteger(n) && n > 0 && Number.isInteger(buffers) && buffers > 0 && copyMs > 0 && computeMs > 0)) throw new Error('参数必须为正数');
    const chunks = [], freeAt = new Array(buffers).fill(0), lastUser = new Array(buffers).fill(-1), corrupted = [];
    let copyFree = 0, compFree = 0;
    for (let i = 0; i < n; i++) {
      const buf = i % buffers;
      const copyStart = Math.max(copyFree, wait ? freeAt[buf] : 0), copyEnd = copyStart + copyMs;
      const prev = lastUser[buf];
      if (prev >= 0 && copyStart < chunks[prev].compEnd) { chunks[prev].corrupted = true; corrupted.push(prev); }
      const compStart = Math.max(copyEnd, compFree), compEnd = compStart + computeMs;
      chunks.push({ i, buf, copyStart, copyEnd, compStart, compEnd, corrupted: false });
      copyFree = copyEnd; compFree = compEnd; freeAt[buf] = compEnd; lastUser[buf] = i;
    }
    return { chunks, corrupted, total: compFree, serial: n * (copyMs + computeMs) };
  }

  // Two or more buffers, both engines independent: first copy + (n - 1) x the slower stage + last compute.
  const pipelineFormula = (n, c, k) => c + (n - 1) * Math.max(c, k) + k;

  const pages = (bytes, page) => Math.ceil(bytes / page);

  // A 4-page buffer handed to a DMA engine. Without pinning, memory pressure moves page 2 to another frame
  // halfway through; the engine still reads the physical frames it was given.
  function pinTimeline(pinned) {
    const start = [2, 5, 3, 7], steps = [];
    let frames = start.slice(), done = 0;
    const dmaFrames = start.slice();
    const push = (key) => steps.push({ key, frames: frames.slice(), dmaFrames: dmaFrames.slice(), done, ok: frames.every((f, i) => i >= done || dmaFrames[i] === f) && (key !== 'finish' || frames.every((f, i) => dmaFrames[i] === f)) });
    push('alloc');
    push('handoff');
    done = 2; push('copying');
    if (!pinned) frames = [2, 5, 6, 7];
    push('pressure');
    done = 4; push('resume');
    push('finish');
    return steps;
  }

  const api = { doubleBuffer, pipelineFormula, pages, pinTimeline };
  root.VizMath = root.VizMath || {};
  root.VizMath.dma = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 15 widgets. Teaching model, not a Strata measurement.
   The step-buffer layout follows include/strata/kernels/qsa.hpp at the pinned commit. */
(function (root) {
  'use strict';
  const IDX_BLOCK = 4, IDX_TOP_K = 2048, SELECTION_CAP = IDX_TOP_K + IDX_BLOCK - 1;   // 2051

  const posInt = (x, name) => { if (!Number.isInteger(x) || x < 1) throw new Error(name + ' 必须是正整数'); };
  const nonNeg = (x, name) => { if (!(x >= 0) || !Number.isFinite(x)) throw new Error(name + ' 不能为负'); };

  // Host submits launch i during [i·L, (i+1)·L]; the GPU starts it when both the submission and the previous kernel are done.
  function timeline(works, L) {
    nonNeg(L, 'L');
    const kernels = [];
    let gpuFree = 0;
    works.forEach((w, i) => {
      nonNeg(w, 'w');
      const submitStart = i * L, submitEnd = (i + 1) * L;
      const start = Math.max(submitEnd, gpuFree), end = start + w;
      kernels.push({ submitStart, submitEnd, start, end });
      gpuFree = end;
    });
    const total = gpuFree, busy = works.reduce((a, b) => a + b, 0);
    return { kernels, total, busy, busyRatio: total > 0 ? busy / total : 0, launches: works.length };
  }

  // n kernels of w µs each, every one launched separately at L µs of host cost.
  function direct(n, w, L) { posInt(n, 'n'); nonNeg(w, 'w'); return timeline(Array(n).fill(w), L); }

  // Groups of g neighbouring kernels fused into one launch; the work inside a group adds up.
  function fused(n, w, L, g) {
    posInt(n, 'n'); posInt(g, 'g'); nonNeg(w, 'w');
    const works = [];
    for (let left = n; left > 0; left -= g) works.push(Math.min(g, left) * w);
    return timeline(works, L);
  }

  // One graph launch (G µs of host cost), then the n recorded nodes run back to back.
  function graph(n, w, G) {
    posInt(n, 'n'); nonNeg(w, 'w'); nonNeg(G, 'G');
    const kernels = [];
    for (let i = 0; i < n; i++) kernels.push({ submitStart: 0, submitEnd: G, start: G + i * w, end: G + (i + 1) * w });
    const total = G + n * w, busy = n * w;
    return { kernels, total, busy, busyRatio: total > 0 ? busy / total : 0, launches: 1 };
  }

  // The four per-token values qsa.hpp keeps in one device buffer: pos, n_kv, completed blocks, selection width.
  function stepBuffer(pos) {
    if (!Number.isInteger(pos) || pos < 0) throw new Error('pos 必须是非负整数');
    const nKv = pos + 1;
    return [pos, nKv, Math.floor(nKv / IDX_BLOCK), Math.min(nKv, SELECTION_CAP)];
  }

  // Replays a captured "write token at pos" graph for `tokens` tokens. 'frozen': pos was a kernel argument
  // captured as 0. 'buffer': the kernel reads pos from a fixed-address device buffer the host rewrites each token.
  function replay(mode, tokens, size = 8) {
    if (mode !== 'frozen' && mode !== 'buffer') throw new Error('mode 只能是 frozen 或 buffer');
    posInt(tokens, 'tokens');
    const cells = Array(size).fill(null);
    let nKv = 0;
    for (let t = 0; t < tokens; t++) {
      const pos = mode === 'frozen' ? 0 : t;
      if (pos < size) cells[pos] = t;
      nKv = stepBuffer(pos)[1];
    }
    return { cells, nKv };
  }

  const api = { IDX_BLOCK, IDX_TOP_K, SELECTION_CAP, timeline, direct, fused, graph, stepBuffer, replay };
  root.VizMath = root.VizMath || {};
  root.VizMath.launch = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 16 widget. Teaching model, not a Strata throughput prediction.
   DENSE_RATIO is the default in include/strata/spec/controller.hpp at the pinned commit. */
(function (root) {
  'use strict';
  const LAYERS = 48;
  // Time of a dense pass over n = 1..9 tokens, relative to one token (upstream default, native MMVQ measurement).
  const DENSE_RATIO = [1.0, 1.05, 1.3, 1.45, 1.85, 2.2, 2.6, 3.0, 3.3];

  const posInt = (x, name) => { if (!Number.isInteger(x) || x < 1) throw new Error(name + ' 必须是正整数'); };

  // Chunk sizes for a prompt of n tokens cut into chunks of c.
  function chunks(n, c) {
    posInt(n, 'n'); posInt(c, 'C');
    const out = [];
    for (let left = n; left > 0; left -= c) out.push(Math.min(c, left));
    return out;
  }

  // One chunk of c tokens through the 48 layers. w: ms to bring one pass of weights in; u: ms of compute per token.
  // overlap = false: each layer moves its weights, then computes. overlap = true: layer l+1 moves while layer l computes.
  function chunkTime(c, w, u, overlap) {
    if (!(w >= 0) || !(u >= 0)) throw new Error('时间不能为负');
    const a = w / LAYERS, b = c * u / LAYERS;
    return overlap ? a + (LAYERS - 1) * Math.max(a, b) + b : LAYERS * (a + b);
  }

  // Per-layer start/end times of one chunk, consistent with chunkTime. With overlap the copy of layer l may run
  // while layer l-1 computes (a ring that holds two layers); without it each layer copies, then computes.
  function layerSchedule(c, w, u, overlap) {
    const a = w / LAYERS, b = c * u / LAYERS, out = [];
    for (let l = 0; l < LAYERS; l++) {
      const prev = out[l - 1], prev2 = out[l - 2];
      const cs = overlap ? Math.max(prev ? prev.copy[1] : 0, prev2 ? prev2.comp[1] : 0) : (prev ? prev.comp[1] : 0);
      const ce = cs + a, ks = Math.max(ce, prev ? prev.comp[1] : 0);
      out.push({ copy: [cs, ce], comp: [ks, ks + b] });
    }
    return { layers: out, end: out[LAYERS - 1].comp[1] };
  }

  function run(n, c, w, u, overlap) {
    const sizes = chunks(n, c);
    const times = sizes.map(s => chunkTime(s, w, u, overlap));
    const totalMs = times.reduce((x, y) => x + y, 0);
    return { chunks: sizes, times, totalMs, tokPerSec: totalMs > 0 ? n / (totalMs / 1000) : Infinity };
  }

  // Chunk size at which a chunk's compute takes as long as its weight trip.
  function breakEven(w, u) { if (!(u > 0)) throw new Error('u 必须大于零'); return w / u; }

  // Dense-pass cost per token when n tokens share one pass, relative to a lone token.
  function perTokenCost(n) {
    if (!Number.isInteger(n) || n < 1 || n > DENSE_RATIO.length) throw new Error('n 必须在 1 到 9 之间');
    return DENSE_RATIO[n - 1] / n;
  }

  const api = { LAYERS, DENSE_RATIO, chunks, chunkTime, layerSchedule, run, breakEven, perTokenCost };
  root.VizMath = root.VizMath || {};
  root.VizMath.prefill = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 17 widgets. Budget exercise and teaching model, not an allocator simulation.
   Geometry and formats from geometry.hpp, qsa.hpp, kv_q8.hpp, kv_q4.hpp, kv_stream.hpp and session.cpp at the pinned commit. */
(function (root) {
  'use strict';
  const QSA_LAYERS = 12, KV_HEADS = 2, HEAD_DIM = 256;
  // Bytes of one cell (one token, one QSA layer, both KV heads, K and V).
  const int8Head = HEAD_DIM + (HEAD_DIM / 64) * 2;        // codes + one fp16 scale per 64 values
  const q4Head = (HEAD_DIM / 32) * 18;                     // ggml block_q4_0: 32 values in 18 bytes
  const CELL_BYTES = {
    f16: KV_HEADS * HEAD_DIM * 2 * 2,
    int8: KV_HEADS * int8Head * 2,
    k8v4: KV_HEADS * (int8Head + q4Head),                  // INT8 K + rotated Q4_0 V
    q4: KV_HEADS * q4Head * 2,
  };
  // 36 GDN layers × (recurrent state 128 × 48 × 128 + conv history 10240 × 3) floats.
  const GDN_STATE_BYTES = 36 * (128 * 48 * 128 + 10240 * 3) * 4;
  const RESIDENT_CELLS = 32768, STREAM_FROM = 65536;       // --kv-resident 32768; streaming from 64K

  function perToken(fmt) {
    if (!(fmt in CELL_BYTES)) throw new Error('未知的 KV 格式：' + fmt);
    return QSA_LAYERS * CELL_BYTES[fmt];
  }

  function units(bytes) {
    return { bytes, kb: bytes / 1e3, kib: bytes / 1024, mb: bytes / 1e6, mib: bytes / 2 ** 20, gb: bytes / 1e9, gib: bytes / 2 ** 30 };
  }

  // One running conversation plus (sessions - 1) parked in host RAM.
  function budget({ ctx, sessions, fmt, streaming }) {
    if (!Number.isInteger(ctx) || ctx < 1) throw new Error('上下文长度必须是正整数');
    if (!Number.isInteger(sessions) || sessions < 1) throw new Error('对话数至少为 1');
    const pt = perToken(fmt), kvOne = pt * ctx;
    const streams = streaming && ctx >= STREAM_FROM;        // every format streams, K8V4 too (v0.1.40, #711)
    const vramKv = pt * (streams ? RESIDENT_CELLS : ctx), ramKv = streams ? kvOne : 0;
    const parked = (sessions - 1) * (kvOne + GDN_STATE_BYTES);
    return { perToken: pt, kvOne, streams, vramKv, ramKv, gdn: GDN_STATE_BYTES, parked,
      vram: vramKv + GDN_STATE_BYTES, ram: ramKv + parked };
  }

  // ---- paging: a residency map over VRAM slots with a CLOCK (second chance) sweep, as kv_stream.hpp describes ----
  function pagingState(nBlocks, nSlots) {
    return { table: Array(nBlocks).fill(-1), slotBlock: Array(nSlots).fill(-1), ref: Array(nSlots).fill(0), hand: 0 };
  }

  // Makes every selected block resident. Returns the hits and, per miss, the slot it took and the block it evicted.
  function resolve(s, selected) {
    const blocks = [...new Set(selected)];
    if (blocks.length > s.slotBlock.length) throw new Error('一次选中的块多于显存槽位');
    const used = new Set(), hits = [], misses = [];
    for (const b of blocks) if (s.table[b] >= 0) { hits.push(b); s.ref[s.table[b]] = 1; used.add(s.table[b]); }
    for (const b of blocks) {
      if (s.table[b] >= 0) continue;
      let slot = -1;
      for (let guard = 0; guard < 3 * s.slotBlock.length && slot < 0; guard++) {
        const h = s.hand;
        s.hand = (s.hand + 1) % s.slotBlock.length;
        if (used.has(h)) continue;
        if (s.slotBlock[h] >= 0 && s.ref[h]) { s.ref[h] = 0; continue; }
        slot = h;
      }
      const evicted = s.slotBlock[slot];
      if (evicted >= 0) s.table[evicted] = -1;
      s.slotBlock[slot] = b; s.table[b] = slot; s.ref[slot] = 1; used.add(slot);
      misses.push({ block: b, slot, evicted });
    }
    return { hits, misses };
  }

  const api = { QSA_LAYERS, CELL_BYTES, GDN_STATE_BYTES, RESIDENT_CELLS, STREAM_FROM, perToken, units, budget, pagingState, resolve };
  root.VizMath = root.VizMath || {};
  root.VizMath.kv = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure logic behind the chapter 18 widget. Teaching model of the greedy verify window.
   The accept loop mirrors src/program/generate.cpp at the pinned commit:
     while (a < T - 1 && window[a + 1] == outv[a]) ++a;   ver.commit(a + 1);  */
(function (root) {
  'use strict';
  const MAX_T = 8;                                   // kVerifyMaxT in verify_kernels.hpp
  const WRONG = '✗';

  // window[0] is the last accepted token, window[1..] the drafts; outv[t] is the target's pick after window[t].
  function accepted(window, outv) {
    let a = 0;
    while (a < window.length - 1 && window[a + 1] === outv[a]) a++;
    return a;
  }

  // One verify round over `text`, the sequence the target would write. pos indexes the last accepted token.
  function round(text, pos, drafts) {
    const T = drafts.length + 1;
    if (T > MAX_T) throw new Error('窗口最多 8 行');
    const window = [text[pos], ...drafts];
    const outv = window.map((_, t) => text[pos + t + 1]);
    const a = accepted(window, outv);
    return {
      window, outv, a, nKeep: a + 1,
      emitted: [...drafts.slice(0, a), outv[a]],
      rejected: drafts.slice(a),
      nextPos: pos + a + 1,
    };
  }

  // k teaching drafts after pos: correct guesses, except a wrong one at 1-based position `miss` (null: none).
  function drafts(text, pos, k, miss, alt = t => WRONG + t) {
    if (!Number.isInteger(k) || k < 1) throw new Error('k 必须是正整数');
    const n = Math.min(k, text.length - 1 - pos);
    const out = [];
    for (let i = 1; i <= n; i++) out.push(i === miss ? alt(text[pos + i]) : text[pos + i]);
    return out;
  }

  const api = { MAX_T, WRONG, accepted, round, drafts };
  root.VizMath = root.VizMath || {};
  root.VizMath.spec = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 19 widgets. Teaching model of the draft-length decision.
   stepMs / choose / observe follow src/spec/controller.cpp and include/strata/spec/controller.hpp
   at the pinned commit (CostModel defaults, min_gain 0.05, ema 0.05, K_MAX 8). Acceptance in the
   simulation is drawn from a seeded generator: a teaching assumption, not a Strata measurement. */
(function (root) {
  'use strict';
  const K_MAX = 8;
  const DEFAULT_COST = Object.freeze({
    denseMs: 11.0,
    denseRatio: [1.0, 1.05, 1.3, 1.45, 1.85, 2.2, 2.6, 3.0, 3.3],
    cpuAllMissMs: 15.8,
    hitRate: 0.55,
    distinctRatio: [1.0, 1.70, 2.31, 2.88, 3.40, 3.89, 4.35, 4.80, 5.2],
    extraUseCost: 0.25,
    syncMs: 2.4,
    mtpDraftMs: 1.2,
  });
  const MIN_GAIN = 0.05, ALPHA = 0.05, PRIOR = 0.86;

  const prob = (p, name) => { if (!(p >= 0 && p <= 1)) throw new Error(name + ' 必须在 0 到 1 之间'); return p; };
  const intK = (k) => { if (!Number.isInteger(k) || k < 0) throw new Error('k 必须是非负整数'); return k; };

  // Step time for verifying n = k + 1 tokens plus drafting k tokens (CostModel::step_ms, MTP drafts).
  function stepMs(k, cost = DEFAULT_COST) {
    intK(k);
    const n = Math.min(Math.max(k + 1, 1), K_MAX + 1);
    const dense = cost.denseMs * cost.denseRatio[n - 1];
    const u = cost.distinctRatio[n - 1];
    const usesPerExpert = n / u;
    const cpu = (1 - cost.hitRate) * cost.cpuAllMissMs * u * (1 + cost.extraUseCost * (usesPerExpert - 1));
    const draft = Math.min(k, K_MAX) * cost.mtpDraftMs;
    return { k, n, dense, cpu, sync: cost.syncMs, draft, total: dense + cpu + cost.syncMs + draft };
  }

  // E = 1 + p1 + p1p2 + ... ; p is one number (same at every position) or an array of conditional rates.
  function expected(p, k) {
    intK(k);
    const arr = Array.isArray(p);
    if (arr && p.length < k) throw new Error('概率数组比 k 短');
    let e = 1, run = 1;
    for (let i = 0; i < k; i++) { run *= prob(arr ? p[i] : p, '接受率'); e += run; }
    return e;
  }

  // Closed form of 1 + p + ... + p^k.
  function geometric(p, k) {
    prob(p, '接受率'); intK(k);
    return p === 1 ? k + 1 : (1 - p ** (k + 1)) / (1 - p);
  }

  // Rates for k = 0..K_MAX in tokens per second; the choice keeps k = 0 unless the best beats it by minGain.
  function choose(p, cost = DEFAULT_COST, minGain = MIN_GAIN) {
    const rows = [];
    for (let k = 0; k <= K_MAX; k++) {
      const e = k === 0 ? 1 : expected(p, k), s = stepMs(k, cost);
      rows.push({ k, e, ms: s.total, step: s, rate: e / s.total * 1000 });
    }
    const baseline = rows[0].rate;
    let best = rows[0];
    for (const r of rows) if (r.rate > best.rate) best = r;
    const pick = best.k > 0 && best.rate < baseline * (1 + minGain) ? rows[0] : best;
    return { k: pick.k, e: pick.e, rate: pick.rate, ms: pick.ms, bestK: best.k, bestRate: best.rate, baseline, threshold: baseline * (1 + minGain), rows };
  }

  function ema(prev, x, alpha) {
    if (!(alpha >= 0 && alpha <= 1)) throw new Error('alpha 必须在 0 到 1 之间');
    return prev + alpha * (x - prev);
  }

  // Rounds until an old value's weight drops to one half: (1 - alpha)^h = 1/2.
  function halfLife(alpha) {
    if (!(alpha > 0 && alpha < 1)) throw new Error('alpha 必须在 0 到 1 之间（不含端点）');
    return Math.log(0.5) / Math.log(1 - alpha);
  }

  // Standard deviation of an EMA fed with 0/1 outcomes of a fixed rate p, once it has settled.
  function emaNoise(alpha, p) {
    prob(p, 'p');
    if (!(alpha > 0 && alpha <= 1)) throw new Error('alpha 必须在 0 到 1 之间');
    return Math.sqrt(alpha / (2 - alpha) * p * (1 - p));
  }

  // Controller::observe for MTP drafts. 'censored' updates positions 0..accepted (the first rejection included);
  // 'naive' is the wrong variant that also records every position after the first rejection as a failure.
  function observe(pArr, k, accepted, alpha = ALPHA, mode = 'censored') {
    const p = pArr.slice();
    if (k <= 0) return p;
    accepted = Math.min(Math.max(accepted, 0), k);
    const seen = mode === 'naive' ? k : Math.min(k, accepted + 1);
    for (let i = 0; i < seen; i++) p[i] = ema(p[i], i < accepted ? 1 : 0, alpha);
    if (accepted === k && k < K_MAX) for (let i = k; i < K_MAX; i++) p[i] = ema(p[i], p[k - 1], alpha);
    return p;
  }

  // Small seeded generator (mulberry32) so a run can be replayed exactly.
  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  // Rounds of draft -> verify -> observe. The true conditional acceptance is the same at every position and jumps
  // from pBefore to pAfter at round switchAt. window 'auto' lets choose() pick k from the estimates (the Controller
  // loop); a number keeps k fixed (like an MTP window set by --spec) and only reports what choose() would pick.
  // est[i] is the estimate before round i is observed.
  function simulate({ rounds = 300, switchAt = 150, pBefore = PRIOR, pAfter = 0.55, alpha = ALPHA, mode = 'censored', seed = 7, window = 'auto', cost = DEFAULT_COST } = {}) {
    prob(pBefore, 'pBefore'); prob(pAfter, 'pAfter');
    if (window !== 'auto') intK(window);
    const rand = rng(seed);
    let p = Array(K_MAX).fill(PRIOR), tokens = 0, ms = 0;
    const est = [], k = [], suggested = [], accepted = [], truth = [];
    for (let i = 0; i < rounds; i++) {
      const pt = i < switchAt ? pBefore : pAfter;
      const c = choose(p, cost);
      const kk = window === 'auto' ? c.k : Math.min(window, K_MAX);
      let a = 0;
      while (a < kk && rand() < pt) a++;
      est.push(p); k.push(kk); suggested.push(c.k); accepted.push(a); truth.push(pt);
      tokens += a + 1; ms += stepMs(kk, cost).total;
      p = observe(p, kk, a, alpha, mode);
    }
    return { est, k, suggested, accepted, truth, tokens, ms, rate: tokens / ms * 1000, final: p };
  }

  const api = { K_MAX, DEFAULT_COST, MIN_GAIN, ALPHA, PRIOR, stepMs, expected, geometric, choose, ema, halfLife, emaNoise, observe, rng, simulate };
  root.VizMath = root.VizMath || {};
  root.VizMath.draft = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 20 widgets. Teaching model, not Strata code.
   match() mirrors conversation_prefix() and the steering check in ConversationCache::best()
   (include/strata/core/conversation_cache.hpp at the pinned commit). branch() is a textbook
   copy-on-write page model; Strata does not share pages between conversations. */
(function (root) {
  'use strict';
  // 36 GDN layers × state (S, h_v, S) f32 with S = 128, h_v = 48 (layout.hpp, gdn.hpp).
  const GDN_STATE_BYTES = 36 * 128 * 48 * 128 * 4;
  const REASONS = ['hit', 'steering', 'empty', 'not-shorter', 'tokens', 'image'];

  // entry / req: { ids: number[], imgs: [{ start, hash }], cvec: boolean }
  function match(entry, req) {
    const prompt = req.ids, n = entry.ids.length;
    const miss = reason => ({ tokens: 0, tail: prompt.length, reason });
    if (entry.cvec !== req.cvec) return miss('steering');
    if (n === 0) return miss('empty');
    if (n >= prompt.length) return miss('not-shorter');
    for (let i = 0; i < n; i++) if (entry.ids[i] !== prompt[i]) return miss('tokens');
    let j = 0;
    for (const im of req.imgs) {
      if (im.start >= n) continue;
      const c = entry.imgs[j++];
      if (!c || c.start !== im.start || c.hash !== im.hash) return miss('image');
    }
    if (j !== entry.imgs.length) return miss('image');
    return { tokens: n, tail: prompt.length - n, reason: 'hit' };
  }

  function pages(tokens, page) {
    if (!Number.isInteger(tokens) || tokens < 0) throw new Error('token 数必须是非负整数');
    if (!Number.isInteger(page) || page < 1) throw new Error('每页 token 数必须是正整数');
    const full = Math.floor(tokens / page), rest = tokens % page, partial = rest ? 1 : 0;
    return { full, partial, total: full + partial, room: rest ? page - rest : 0 };
  }

  // Two branches A and B continue one prefix. mode 'copy': B copies every prefix page at the fork.
  // mode 'cow': both reference the prefix pages; the first write into a shared page copies it.
  function branch({ prefix, tailA, tailB, page, mode }) {
    if (mode !== 'copy' && mode !== 'cow') throw new Error('mode 只能是 copy 或 cow');
    const p = pages(prefix, page);
    pages(tailA, page); pages(tailB, page);
    const rest = prefix % page;
    const fresh = t => Math.ceil(Math.max(0, t - p.room) / page);
    const newA = fresh(tailA), newB = fresh(tailB);
    const tailPages = (t, first) => { const out = []; let left = Math.max(0, t - p.room); for (let i = 0; i < first; i++) { out.push({ tokens: Math.min(page, left), kind: 'own' }); left -= page; } return out; };
    const A = [], B = [];
    let copied = 0, shared = 0;
    if (mode === 'copy') {
      for (let i = 0; i < p.total; i++) {
        const tok = i < p.full ? page : rest;
        A.push({ tokens: tok + (i === p.full ? Math.min(tailA, p.room) : 0), kind: 'orig' });
        B.push({ tokens: tok + (i === p.full ? Math.min(tailB, p.room) : 0), kind: 'copied' });
      }
      copied = p.total;
    } else {
      for (let i = 0; i < p.full; i++) { A.push({ tokens: page, kind: 'shared' }); B.push({ tokens: page, kind: 'shared' }); }
      shared = p.full;
      if (p.partial) {
        const wa = tailA > 0, wb = tailB > 0;
        // First writer (A, then B) copies the shared half-full page; a later writer finds it unshared.
        const kindA = wa ? 'copied' : (wb ? 'orig' : 'shared');
        const kindB = wb ? (wa ? 'inplace' : 'copied') : (wa ? 'orig' : 'shared');
        A.push({ tokens: rest + Math.min(tailA, p.room), kind: kindA });
        B.push({ tokens: rest + Math.min(tailB, p.room), kind: kindB });
        if (wa || wb) copied = 1; else shared += 1;
      }
    }
    A.push(...tailPages(tailA, newA));
    B.push(...tailPages(tailB, newB));
    const physicalPages = mode === 'copy' ? 2 * p.total + newA + newB : p.total + copied + newA + newB;
    return { prefixPages: p.total, sharedPages: shared, copiedPages: copied, newA, newB, physicalPages, stateCopies: 1, layout: { A, B } };
  }

  function prefillSeconds(tokens, rate = 1000) {
    if (!(rate > 0)) throw new Error('速度必须大于零');
    return tokens / rate;
  }

  const api = { GDN_STATE_BYTES, REASONS, match, pages, branch, prefillSeconds };
  root.VizMath = root.VizMath || {};
  root.VizMath.prefix = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 21 widgets. Teaching model, not a Strata scheduler.
   Hand-off sizes from include/strata/core/verify.hpp (handoff_floats), geometry.hpp (hc = 4, n_embd = 2560)
   and src/prefill/prefill.cpp (D = N * HC rows) at the pinned commit. Stage times and link latency are inputs. */
(function (root) {
  'use strict';
  const N_EMBD = 2560, HC = 4, LAYERS = 48;
  const DECODE_HANDOFF_FLOATS = HC * N_EMBD + N_EMBD + HC;   // residual R + pending write bo + inject
  const DECODE_HANDOFF_BYTES = DECODE_HANDOFF_FLOATS * 4;
  const PREFILL_ROW_BYTES = HC * N_EMBD * 4;                 // the prompt path hands on the residual rows only
  // Per-direction peak of common links, GB/s (decimal). PCIe from the PCI-SIG generation table; NVLink 4.0 = H100, 18 links.
  const LINKS = [
    { id: 'p4x4', gbps: 7.9 }, { id: 'p3x16', gbps: 15.8 }, { id: 'p4x16', gbps: 31.5 },
    { id: 'p5x16', gbps: 63 }, { id: 'nvl4', gbps: 450 },
  ];

  const pos = (v, name) => { if (!(Number.isFinite(v) && v > 0)) throw new Error(name + ' 必须大于零'); return v; };
  const nonneg = (v, name) => { if (!(Number.isFinite(v) && v >= 0)) throw new Error(name + ' 不能为负'); return v; };
  const count = (v, name) => { if (!Number.isInteger(v) || v < 1) throw new Error(name + ' 必须是正整数'); return v; };

  function prefillChunkBytes(tokens) { return count(tokens, '块大小') * PREFILL_ROW_BYTES; }

  // Two stages, two hand-off buffers. Stage A reads chunk c in a ms, then copies it out in x ms; stage B copies it
  // in (x ms), then reads it in b ms. A hands chunk c on only after B finished chunk c-1, then moves to chunk c+1.
  function pipeline(a, b, x, n) {
    pos(a, '前一张卡的时间'); pos(b, '后一张卡的时间'); nonneg(x, '搬运时间'); count(n, '块数');
    const chunks = [];
    let aStart = 0, prevBEnd = 0;
    for (let c = 0; c < n; c++) {
      const aEnd = aStart + a + x;
      const bStart = Math.max(aEnd, prevBEnd);
      const bEnd = bStart + x + b;
      chunks.push({ aStart, aEnd, bStart, bEnd });
      prevBEnd = bEnd;
      aStart = bStart;
    }
    const total = prevBEnd, serial = n * (a + b);
    return {
      chunks, total, serial, speedup: serial / total,
      idleA: total - n * (a + x), idleB: total - n * (b + x),
      steady: Math.max(a + x, b + x),
    };
  }

  // One crossing of a link: fixed latency plus bytes over bandwidth. Microseconds.
  function crossUs(bytes, gbps, latencyUs) { nonneg(bytes, '字节数'); pos(gbps, '带宽'); nonneg(latencyUs, '延迟'); return latencyUs + bytes / (gbps * 1e3); }

  // Layer split: one hand-off per verify window, through pinned host RAM, so it crosses PCIe twice.
  function layerSplitWindow(tokens, gbps, latencyUs) {
    count(tokens, '窗口 token 数');
    const each = tokens * DECODE_HANDOFF_BYTES;
    return { crossings: 2, bytes: 2 * each, us: 2 * crossUs(each, gbps, latencyUs) };
  }

  // Hypothetical tensor parallelism on the same model: two syncs per layer, each moving one 2560-float row per token.
  function tensorWindow(tokens, gbps, latencyUs) {
    count(tokens, '窗口 token 数');
    const syncs = 2 * LAYERS, each = tokens * N_EMBD * 4;
    return { crossings: syncs, bytes: syncs * each, us: syncs * crossUs(each, gbps, latencyUs) };
  }

  // A 2048-token prompt chunk's residual rows: device -> pinned host -> next device. Milliseconds, bandwidth only.
  function prefillHandoffMs(tokens, gbps) { return 2 * prefillChunkBytes(tokens) / (pos(gbps, '带宽') * 1e9) * 1000; }

  const api = { N_EMBD, HC, LAYERS, DECODE_HANDOFF_FLOATS, DECODE_HANDOFF_BYTES, PREFILL_ROW_BYTES, LINKS, prefillChunkBytes, pipeline, crossUs, layerSplitWindow, tensorWindow, prefillHandoffMs };
  root.VizMath = root.VizMath || {};
  root.VizMath.pipeline = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure logic behind the chapter 22 widgets. Teaching model, not Strata code.
   The branch rules mirror files at the pinned commit 477ac13 (v0.1.45):
   include/strata/kernels/dp4a.hpp, include/strata/hip_compat/intrinsics.hpp, cmake/hip_backend.cmake,
   CMakeLists.txt (CUDA guard), src/program/generate.cpp and src/kernels/cpu/native_expert.cpp. */
(function (root) {
  'use strict';

  // Four signed bytes -> one int32, lane 0 in the low byte (little-endian, as on x86 and both GPU families).
  function pack(bytes) {
    if (!Array.isArray(bytes) || bytes.length !== 4) throw new Error('需要 4 个字节');
    let w = 0;
    bytes.forEach((v, i) => {
      if (!Number.isInteger(v) || v < -128 || v > 127) throw new Error('每个字节必须是 -128 到 127 的整数');
      w |= (v & 0xff) << (8 * i);
    });
    return w | 0;
  }
  function unpack(word) {
    return [0, 1, 2, 3].map(i => { const v = (word >>> (8 * i)) & 0xff; return v < 0x80 ? v : v - 0x100; });
  }

  // CUDA's signed __dp4a: c + sum of four signed byte products, modulo 2^32.
  function dp4aRef(a, b, c) {
    const x = unpack(a), y = unpack(b);
    let s = c | 0;
    for (let i = 0; i < 4; i++) s = (s + x[i] * y[i]) | 0;
    return s;
  }
  // The portable HIP branch (gfx1010, gfx1011, gfx1034, gfx1152, ...): unsigned 32-bit accumulation, then reinterpret as signed.
  function dp4aHipLoop(a, b, c) {
    let sum = c >>> 0;
    for (let lane = 0; lane < 4; lane++) {
      const sb = w => { const v = (w >>> (lane * 8)) & 0xff; return v < 0x80 ? v : v - 0x100; };
      sum = (sum + ((sb(a) * sb(b)) >>> 0)) >>> 0;
    }
    return sum | 0;
  }
  // The RDNA1 (gfx1012) SDWA sequence: four sign-extended byte products (v_mul_i32_i24), added two at a time
  // into the accumulator with v_add3_u32, which wraps modulo 2^32.
  function dp4aSdwa(a, b, c) {
    const x = unpack(a), y = unpack(b);
    let acc = c >>> 0;
    acc = (acc + ((x[0] * y[0]) >>> 0) + ((x[1] * y[1]) >>> 0)) >>> 0;
    acc = (acc + ((x[2] * y[2]) >>> 0) + ((x[3] * y[3]) >>> 0)) >>> 0;
    return acc | 0;
  }
  // The CUDA sm_60 fallback: four PTX vmad byte-select multiply-adds (signed bytes) into an int32 accumulator.
  // Same integer as the byte-wise C form it replaced in v0.1.40.2 (upstream: tools/sm60_dp4a_check.cu).
  function dp4aSm60(a, b, c) {
    const x = unpack(a), y = unpack(b);
    return (c + x[0] * y[0] + x[1] * y[1] + x[2] * y[2] + x[3] * y[3]) | 0;
  }

  // v0.1.44 adds gfx1103 (Radeon 780M) to the sudot4 list.
  const SUDOT4 = ['gfx1100', 'gfx1101', 'gfx1102', 'gfx1103', 'gfx1150', 'gfx1151', 'gfx1200', 'gfx1201'];
  const SDOT4 = ['gfx1030', 'gfx1031', 'gfx1032'];
  // Which #if branch a call to STRATA_DP4A / __dp4a compiles to for one target.
  function dp4aBranch(t) {
    if (t && t.backend === 'cuda') {
      if (!Number.isInteger(t.sm)) throw new Error('需要 sm 编号');
      return t.sm < 61 ? { id: 'cuda-sw', file: 'dp4a.hpp' } : { id: 'cuda-hw', file: 'dp4a.hpp' };
    }
    if (t && t.backend === 'hip') {
      const base = String(t.arch || '').replace(/:.*$/, '');
      if (SUDOT4.includes(base)) return { id: 'hip-sudot4', file: 'intrinsics.hpp' };
      if (SDOT4.includes(base)) return { id: 'hip-sdot4', file: 'intrinsics.hpp' };
      // gfx1012 (RDNA1): the SDWA sequence, unless -DSTRATA_GFX1012_PORTABLE_DOT=ON asks for the portable loop.
      if (base === 'gfx1012' && !t.portableDot) return { id: 'hip-sdwa', file: 'intrinsics.hpp' };
      return { id: 'hip-loop', file: 'intrinsics.hpp' };
    }
    throw new Error('未知后端');
  }

  // cmake/hip_backend.cmake lines 13-36. v0.1.45 adds gfx1032 (RX 6600) to the unvalidated list.
  function hipTier(arch) {
    const base = String(arch).replace(/:.*$/, '');
    if (['gfx1100', 'gfx1201'].includes(base)) return 'validated';
    if (['gfx1101', 'gfx1200'].includes(base)) return 'community';
    if (['gfx1010', 'gfx1011', 'gfx1012', 'gfx1102', 'gfx1103', 'gfx1030', 'gfx1031', 'gfx1032', 'gfx1034', 'gfx1150', 'gfx1151', 'gfx1152'].includes(base)) return 'unvalidated';
    return 'refused';
  }
  // CMakeLists.txt lines 187-195: below 7.5 only with STRATA_EXPERIMENTAL_SM60, below 6.0 never.
  function cudaTier(sm, experimental) {
    if (sm < 60) return 'refused';
    if (sm < 75) return experimental ? 'experimental' : 'refused';
    return 'ok';
  }

  // ggml type ids: IQ2_XXS 16, IQ2_XS 17, IQ3_XXS 18, IQ3_S 21, IQ2_S 22, IQ4_XS 23.
  const TYPES = { iq2_xxs: 16, iq2_xs: 17, iq3_xxs: 18, iq3_s: 21, iq2_s: 22, iq4_xs: 23 };
  const iq512 = t => [16, 17, 18, 21, 22].includes(t);
  const iq256 = t => [16, 17, 18, 21, 22, 23].includes(t);
  const MT_MIN = 2;
  // Which CPU kernel computes an expert's gate/up rows. cpu: { avx2, avx512 } as the CPUID probe reports them.
  function cpuPath({ avx2, avx512, pack: p, nt, noIq512 = false, noIq256 = false }) {
    if (!Number.isInteger(nt) || nt < 1) throw new Error('nt 必须是正整数');
    if (p !== 'q2_0' && !(p in TYPES)) throw new Error('未知的包格式');
    if (!avx2) return { id: 'refuse-avx2' };
    if (p === 'q2_0') return avx512 ? { id: 'strata-vnni' } : { id: 'refuse-avx512' };
    const t = TYPES[p], use512 = avx512 && !noIq512, use256 = !noIq256;
    if (nt >= MT_MIN && (iq512(t) || (!avx512 && iq256(t)))) {
      if (use512 && iq512(t)) return { id: 'iq512' };
      if (use256 && iq256(t)) return { id: 'iq256' };
    }
    return { id: 'ggml' };
  }

  function lanes(registerBits, elementBits) {
    if (![128, 256, 512].includes(registerBits) || ![8, 16, 32].includes(elementBits)) throw new Error('不支持的宽度');
    return registerBits / elementBits;
  }

  function combos(dims) {
    return dims.reduce((p, d) => { if (!Number.isInteger(d) || d < 1) throw new Error('每一维至少 1 项'); return p * d; }, 1);
  }

  const api = { pack, unpack, dp4aRef, dp4aHipLoop, dp4aSdwa, dp4aSm60, dp4aBranch, hipTier, cudaTier, cpuPath, lanes, combos, TYPES, MT_MIN };
  root.VizMath = root.VizMath || {};
  root.VizMath.portable = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure functions behind the chapter 23 widgets: UTF-8 bytes, SSE framing and tag hold-back.
   A teaching subset: data-only SSE with LF / CRLF / CR line ends, and three tags of the model's output.
   Wire shape follows serve/server.py at the pinned commit: `data: ` + JSON + blank line, `: keep-alive`, `data: [DONE]`. */
(function (root) {
  'use strict';
  const enc = new TextEncoder();
  const utf8 = s => enc.encode(s);

  // Bytes in the UTF-8 sequence that starts with byte b; 0 for a continuation or invalid byte.
  function seqLen(b) {
    if (b < 0x80) return 1;
    if ((b & 0xE0) === 0xC0) return 2;
    if ((b & 0xF0) === 0xE0) return 3;
    if ((b & 0xF8) === 0xF0) return 4;
    return 0;
  }

  // Index where an unfinished sequence at the end of `bytes` begins (bytes.length when nothing is unfinished).
  function completeUpTo(bytes) {
    const n = bytes.length;
    for (let i = n - 1; i >= Math.max(0, n - 4); i--) {
      const b = bytes[i];
      if ((b & 0xC0) === 0x80) continue;
      const len = seqLen(b);
      if (len === 0) return n;
      return i + len > n ? i : n;
    }
    return n;
  }

  function concat(a, b) { const out = new Uint8Array(a.length + b.length); out.set(a, 0); out.set(b, a.length); return out; }

  // Incremental decoder: emits complete characters, holds the first bytes of a split one.
  function makeDecoder() {
    let pending = new Uint8Array(0);
    const dec = new TextDecoder('utf-8');
    return {
      push(chunk) {
        const all = concat(pending, chunk), cut = completeUpTo(all);
        pending = all.slice(cut);
        return { text: dec.decode(all.slice(0, cut)), held: pending.length };
      },
      end() { const rest = dec.decode(pending); pending = new Uint8Array(0); return rest; },
    };
  }

  // Each chunk decoded on its own, the way a careless client does it.
  const naiveDecode = chunk => new TextDecoder('utf-8').decode(chunk);

  // SSE framing: a blank line ends an event; `data:` lines join with \n; `:` lines are comments.
  function parseBlock(block) {
    const data = [], notes = [];
    let event = 'message';
    for (const line of block.split(/\r\n|\r|\n/)) {
      if (line.startsWith(':')) notes.push(line.slice(1).replace(/^ /, ''));
      else if (line.startsWith('data:')) data.push(line.slice(5).replace(/^ /, ''));
      else if (line.startsWith('event:')) event = line.slice(6).replace(/^ /, '');
    }
    if (data.length) return { type: 'data', event, data: data.join('\n') };
    if (notes.length) return { type: 'comment', data: notes.join('\n') };
    return null;
  }
  function makeFramer() {
    let buf = '';
    return {
      push(text) {
        buf += text;
        const out = [];
        let mm;
        while ((mm = /\r\n\r\n|\n\n|\r\r/.exec(buf))) {
          const ev = parseBlock(buf.slice(0, mm.index));
          buf = buf.slice(mm.index + mm[0].length);
          if (ev) out.push(ev);
        }
        return out;
      },
      pending() { return buf; },
    };
  }

  // The byte stream for a list of deltas; null stands for a keep-alive comment.
  function wire(deltas, crlf = false) {
    const nl = crlf ? '\r\n' : '\n';
    const parts = deltas.map(d => (d === null ? ': keep-alive' : 'data: ' + JSON.stringify({ delta: d })) + nl + nl);
    return parts.join('') + 'data: [DONE]' + nl + nl;
  }

  // Reproducible chunk sizes in [min, max] that add up to `total` (mulberry32).
  function chunkSizes(total, seed, min = 1, max = 7) {
    if (!(Number.isInteger(min) && Number.isInteger(max) && min >= 1 && max >= min)) throw new Error('分片大小范围无效');
    let s = seed >>> 0;
    const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const out = [];
    let left = total;
    while (left > 0) { const n = Math.min(left, min + Math.floor(rnd() * (max - min + 1))); out.push(n); left -= n; }
    return out;
  }
  function splitBySizes(bytes, sizes) { const out = []; let i = 0; for (const n of sizes) { out.push(bytes.slice(i, i + n)); i += n; } return out; }
  function splitBySize(bytes, size) { const out = []; for (let i = 0; i < bytes.length; i += size) out.push(bytes.slice(i, i + size)); return out; }

  // Correct order: incremental UTF-8 -> SSE framing -> JSON.parse of complete `data`.
  function runCorrect(chunks) {
    const dec = makeDecoder(), fr = makeFramer(), steps = [];
    let output = '', done = false, events = 0, comments = 0;
    for (const c of chunks) {
      const { text, held } = dec.push(c);
      const evs = fr.push(text), deltas = [];
      for (const e of evs) {
        if (e.type === 'comment') { comments++; continue; }
        if (e.data === '[DONE]') { done = true; continue; }
        events++;
        const d = JSON.parse(e.data).delta;
        deltas.push(d);
        output += d;
      }
      steps.push({ size: c.length, text, held, events: evs, deltas, buffered: fr.pending().length });
    }
    return { output, done, events, comments, steps, pending: fr.pending() };
  }

  // Careless order: decode each chunk alone, JSON.parse every `data:` line found inside that chunk.
  function runNaive(chunks) {
    const steps = [];
    let output = '', broken = 0, errors = 0;
    for (const c of chunks) {
      const text = naiveDecode(c), deltas = [];
      const bad = (text.match(/�/g) || []).length;
      broken += bad;
      let err = 0;
      for (const line of text.split(/\r\n|\r|\n/)) {
        if (!line.startsWith('data:')) continue;
        const body = line.slice(5).replace(/^ /, '');
        if (body === '[DONE]') continue;
        try { const d = JSON.parse(body).delta; if (typeof d === 'string') { deltas.push(d); output += d; } else err++; } catch { err++; }
      }
      errors += err;
      steps.push({ size: c.length, text, broken: bad, errors: err, deltas });
    }
    return { output, broken, errors, steps };
  }

  // Bytes of {"delta":s} as JSON: raw UTF-8, or every non-ASCII character written as \uXXXX.
  function jsonBytes(s, asciiOnly) {
    let j = JSON.stringify({ delta: s });
    if (asciiOnly) j = j.replace(/[\u0080-￿]/g, ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4, '0'));
    return utf8(j).length;
  }

  // Hold-back parser for three tags. reasoning --</think>--> content --<tool_call>--> tool --</tool_call>--> content.
  const NEXT = { reasoning: ['</think>', 'content'], content: ['<tool_call>', 'tool'], tool: ['</tool_call>', 'content'] };
  function heldSuffix(buf, tag) {
    for (let n = Math.min(buf.length, tag.length - 1); n > 0; n--) if (tag.startsWith(buf.slice(buf.length - n))) return n;
    return 0;
  }
  function makeTagParser(start = 'reasoning') {
    let state = start, buf = '', call = '';
    return {
      feed(delta) {
        buf += delta;
        const events = [];
        const emit = (kind, text) => { if (text) events.push({ kind, text }); };
        for (;;) {
          const [tag, next] = NEXT[state], i = buf.indexOf(tag);
          if (i < 0) break;
          if (state === 'tool') { emit('tool', call + buf.slice(0, i)); call = ''; } else emit(state, buf.slice(0, i));
          buf = buf.slice(i + tag.length);
          state = next;
        }
        const keep = heldSuffix(buf, NEXT[state][0]);
        if (state === 'tool') { call += buf.slice(0, buf.length - keep); buf = buf.slice(buf.length - keep); return { events, held: call + buf }; }
        emit(state, buf.slice(0, buf.length - keep));
        buf = buf.slice(buf.length - keep);
        return { events, held: buf };
      },
      state: () => state,
    };
  }

  // <function=NAME><parameter=P>V</parameter>...</function> -> { name, args }
  function parseToolXml(s) {
    const name = (/<function=([^>]+)>/.exec(s) || [])[1] || '';
    const args = {};
    for (const [, k, v] of s.matchAll(/<parameter=([^>]+)>([\s\S]*?)<\/parameter>/g)) args[k] = v;
    return { name, args };
  }

  const api = { utf8, seqLen, completeUpTo, makeDecoder, naiveDecode, makeFramer, wire, chunkSizes, splitBySizes, splitBySize, runCorrect, runNaive, jsonBytes, makeTagParser, parseToolXml };
  root.VizMath = root.VizMath || {};
  root.VizMath.sse = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure functions behind the chapter 24 widgets: a teaching request state machine, the serve watchdog's
   allowances (constants from serve/server.py at the pinned commit) and a timing side channel in key comparison. */
(function (root) {
  'use strict';

  // Teaching state machine. Not upstream enums: Strata tracks "queued" / "generating" plus a phase string.
  const TABLE = {
    queued: { admit: 'prefill', cancel: 'cancelled' },
    prefill: { firstToken: 'decoding', cancel: 'cancelling', silent: 'failed' },
    decoding: { finish: 'done', cancel: 'cancelling', silent: 'failed' },
    cancelling: { ack: 'cancelled', silent: 'failed' },
    done: {}, cancelled: {}, failed: {},
  };
  const STATES = Object.keys(TABLE);
  function transition(state, ev) {
    if (!(state in TABLE)) throw new Error('未知状态 ' + state);
    const next = TABLE[state][ev];
    if (!next) throw new Error(`状态 ${state} 不接受事件 ${ev}`);
    return next;
  }
  const allowed = state => Object.keys(TABLE[state] || {});
  const isTerminal = state => state in TABLE && allowed(state).length === 0;

  // serve/server.py: ENGINE_SILENCE_S = 300, PP_CHUNK_MAX = 32768, PP_FLOOR_TOK_S = 50, PP_SLACK = 3.
  const SILENCE = 300, CHUNK_MAX = 32768, FLOOR = 50, SLACK = 3;
  // How long the engine may stay silent before the first prompt-progress line (seconds; Infinity = no time limit;
  // the frozen-engine check of v0.1.41, ENGINE_STALL_S = 90, still applies and is not modelled here).
  function firstAllowance(promptTokens, { silence = SILENCE, chunkMax = CHUNK_MAX, floor = FLOOR } = {}) {
    if (!(silence > 0)) return Infinity;
    return silence + Math.min(promptTokens, chunkMax) / floor;
  }
  // After a chunk of `chunk` tokens read at `rate` tokens/s: the next chunk may take SLACK times as long.
  function nextAllowance(chunk, rate, { silence = SILENCE, slack = SLACK } = {}) {
    if (!(rate > 0) || !(chunk > 0)) throw new Error('块大小和速度必须大于零');
    return Math.max(silence, slack * chunk / rate);
  }

  // Worst-case seconds from the client hanging up to the engine stopping (teaching estimate).
  // Detection: the watch thread looks every 0.5 s. Then the engine finishes its current unit of work.
  function stopDelay(state, { watch = 0.5, chunk = 32768, prefillRate = 2171, decodeRate = 81.8 } = {}) {
    if (state === 'queued') return watch;
    if (state === 'prefill') return watch + chunk / prefillRate;
    if (state === 'decoding') return watch + 1 / decodeRate;
    throw new Error('只有排队、读题、生成三个状态需要取消');
  }

  // Characters compared before the answer is known. Early exit stops at the first mismatch.
  function earlyExitSteps(secret, guess) {
    const n = Math.min(secret.length, guess.length);
    for (let i = 0; i < n; i++) if (secret[i] !== guess[i]) return i + 1;
    return n;
  }
  const constantSteps = secret => secret.length;

  // Measured "time" for each candidate at the next position, the rest padded with a filler.
  function probe(secret, known, alphabet, mode) {
    const pad = '\u0000'.repeat(Math.max(0, secret.length - known.length - 1));
    return [...alphabet].map(c => (mode === 'early' ? earlyExitSteps(secret, known + c + pad) : constantSteps(secret)));
  }
  // Guess position by position; stop when no single candidate stands out.
  // The last position needs no timing: the right guess is simply accepted.
  function pick(secret, known, alphabet, mode) {
    if (known.length === secret.length - 1) return [...alphabet].map((c, i) => (known + c === secret ? i : -1)).filter(i => i >= 0);
    const t = probe(secret, known, alphabet, mode), max = Math.max(...t);
    return t.map((x, i) => (x === max ? i : -1)).filter(i => i >= 0);
  }
  function attack(secret, alphabet, mode) {
    let known = '', tries = 0;
    while (known.length < secret.length) {
      tries += alphabet.length;
      const best = pick(secret, known, alphabet, mode);
      if (best.length !== 1) return { recovered: known, tries, stuckAt: known.length };
      known += alphabet[best[0]];
    }
    return { recovered: known, tries, stuckAt: -1 };
  }
  const bruteForce = (alphabetSize, len) => alphabetSize ** len;

  const api = { STATES, transition, allowed, isTerminal, SILENCE, CHUNK_MAX, FLOOR, SLACK, firstAllowance, nextAllowance, stopDelay, earlyExitSteps, constantSteps, probe, pick, attack, bruteForce };
  root.VizMath = root.VizMath || {};
  root.VizMath.lifecycle = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure functions behind the chapter 25 widgets: FIFO / SJF / round-robin on the same arrivals, M/M/1 queueing,
   and two teaching estimates for multi-sequence serving. A design exercise: by default upstream Strata serves one
   sequence at a time behind a FIFO (serve/server.py); its opt-in batch slots (since v0.1.39; checked at v0.1.45, 477ac13, docs/BATCHING.md) are not
   modelled here, and nothing here describes an upstream scheduler. */
(function (root) {
  'use strict';

  const PRESETS = {
    convoy: [{ id: 'A', arrive: 0, len: 8 }, { id: 'B', arrive: 1, len: 2 }, { id: 'C', arrive: 2, len: 3 }, { id: 'D', arrive: 3, len: 1 }],
    same: [{ id: 'A', arrive: 0, len: 8 }, { id: 'B', arrive: 0, len: 3 }, { id: 'C', arrive: 0, len: 5 }],
    starve: [{ id: 'B', arrive: 0, len: 2 }, { id: 'A', arrive: 1, len: 6 }, { id: 'C', arrive: 2, len: 2 }, { id: 'D', arrive: 4, len: 2 }, { id: 'E', arrive: 6, len: 2 }],
  };

  // One time unit = the time to generate one token. Returns segments, per-job figures and averages.
  function simulate(jobs, policy, { quantum = 1, switchCost = 0 } = {}) {
    if (!Array.isArray(jobs) || !jobs.length) throw new Error('至少要有一个请求');
    if (!['fifo', 'sjf', 'rr'].includes(policy)) throw new Error('未知调度策略 ' + policy);
    if (!(Number.isInteger(quantum) && quantum >= 1)) throw new Error('时间片必须是正整数');
    for (const j of jobs) if (!(Number.isInteger(j.len) && j.len >= 1 && Number.isInteger(j.arrive) && j.arrive >= 0)) throw new Error('请求长度和到达时间必须是非负整数，长度至少 1');
    const order = jobs.map((j, i) => ({ ...j, i })).sort((a, b) => a.arrive - b.arrive || a.i - b.i);
    const rem = new Map(jobs.map(j => [j.id, j.len])), first = new Map(), finish = new Map();
    const segments = [], decisions = [];
    let t = 0, next = 0, last = null, switches = 0, idle = 0;
    const ready = [];
    const admit = upTo => { while (next < order.length && order[next].arrive <= upTo) ready.push(order[next++]); };
    admit(0);
    while (ready.length || next < order.length) {
      if (!ready.length) { idle += order[next].arrive - t; t = order[next].arrive; admit(t); }
      let k = 0;
      if (policy === 'sjf') ready.forEach((j, i) => { const b = ready[k]; if (j.len < b.len || (j.len === b.len && (j.arrive < b.arrive || (j.arrive === b.arrive && j.i < b.i)))) k = i; });
      const job = ready.splice(k, 1)[0];
      decisions.push({ t, job: job.id, waiting: ready.map(j => j.id) });
      if (last !== null && last !== job.id && switchCost > 0) { segments.push({ job: null, start: t, end: t + switchCost }); t += switchCost; }
      if (last !== null && last !== job.id) switches++;
      const n = policy === 'rr' ? Math.min(quantum, rem.get(job.id)) : rem.get(job.id);
      if (!first.has(job.id)) first.set(job.id, t + 1);
      const prev = segments[segments.length - 1];
      if (prev && prev.job === job.id && prev.end === t) prev.end = t + n; else segments.push({ job: job.id, start: t, end: t + n });
      t += n;
      rem.set(job.id, rem.get(job.id) - n);
      last = job.id;
      admit(t);
      if (rem.get(job.id) === 0) finish.set(job.id, t); else ready.push(job);
    }
    const out = jobs.map(j => {
      const f = finish.get(j.id), ft = first.get(j.id);
      return { id: j.id, arrive: j.arrive, len: j.len, firstToken: ft, finish: f, wait: f - j.arrive - j.len, turnaround: f - j.arrive, first: ft - j.arrive };
    });
    const avg = k => out.reduce((a, j) => a + j[k], 0) / out.length;
    return { segments, decisions, jobs: out, avgWait: avg('wait'), avgTurnaround: avg('turnaround'), avgFirst: avg('first'), makespan: t, switches, idle };
  }

  // M/M/1 queue: arrival rate lambda, service rate mu (same time unit). W, Wq in that unit.
  function mm1(lambda, mu) {
    if (!(lambda >= 0 && mu > 0)) throw new Error('到达率和服务率必须为正');
    const rho = lambda / mu;
    if (rho >= 1) throw new Error('利用率 ρ 必须小于 1，否则队伍会无限变长');
    const W = 1 / (mu - lambda), Wq = rho / (mu - lambda);
    return { rho, W, Wq, L: rho / (1 - rho), Lq: rho * rho / (1 - rho) };
  }

  // Seeded simulation of n customers through one FIFO server with exponential gaps and service times.
  function simulateMM1(lambda, mu, n, seed) {
    let s = seed >>> 0;
    const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const exp = rate => -Math.log(1 - rnd()) / rate;
    let arrive = 0, free = 0, sumW = 0, sumWq = 0, maxQ = 0;
    const ends = [];
    for (let i = 0; i < n; i++) {
      arrive += exp(lambda);
      const start = Math.max(arrive, free), end = start + exp(mu);
      while (ends.length && ends[0] <= arrive) ends.shift();
      maxQ = Math.max(maxQ, ends.length);
      ends.push(end);
      free = end; sumW += end - arrive; sumWq += start - arrive;
    }
    return { W: sumW / n, Wq: sumWq / n, maxInSystem: maxQ + 1 };
  }

  // Expected distinct experts one layer touches when B sequences each pick k of n uniformly (teaching model).
  const distinctExperts = (B, k = 10, n = 512) => n * (1 - Math.pow(1 - k / n, B));
  // GiB for N active sequences: shared weights and caches once, per-sequence state N times (teaching numbers).
  const budget = (N, { shared = 20, perSeq = 2, scratch = 2, reserve = 2 } = {}) => shared + N * perSeq + scratch + reserve;

  const api = { PRESETS, simulate, mm1, simulateMM1, distinctExperts, budget };
  root.VizMath = root.VizMath || {};
  root.VizMath.sched = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 26 widgets: float comparison and a toy mutation-testing matrix.
   Teaching models only. The tolerance rule is Python's math.isclose; nothing here is a Strata kernel. */
(function (root) {
  'use strict';
  const rnd = (x, prec) => (prec === 'f32' ? Math.fround(x) : x);

  // Sums `values` in the given order. Every input and every partial sum is rounded to `prec`.
  // forward / reverse return the running sums; pairwise is a tree, like a GPU reduction.
  function sum(values, order, prec) {
    if (!['f32', 'f64'].includes(prec)) throw new Error('precision 必须是 f32 或 f64');
    const v = values.map(x => rnd(x, prec));
    if (order === 'forward' || order === 'reverse') {
      const seq = order === 'forward' ? v : [...v].reverse();
      const partials = [];
      let s = 0;
      for (const x of seq) { s = rnd(s + x, prec); partials.push(s); }
      return { value: s, partials };
    }
    if (order === 'pairwise') {
      const tree = a => (a.length === 1 ? a[0] : rnd(tree(a.slice(0, a.length >> 1)) + tree(a.slice(a.length >> 1)), prec));
      return { value: v.length ? tree(v) : 0, partials: [] };
    }
    throw new Error('未知的累加顺序：' + order);
  }

  // Python's math.isclose: |a-b| <= max(rtol * max(|a|,|b|), atol). NaN is close to nothing.
  function isClose(a, b, rtol, atol) {
    if (!(rtol >= 0) || !(atol >= 0)) throw new Error('容差必须是非负数');
    if (Number.isNaN(a) || Number.isNaN(b)) return false;
    if (a === b) return true;
    if (!Number.isFinite(a) || !Number.isFinite(b)) return false;
    return Math.abs(a - b) <= Math.max(rtol * Math.max(Math.abs(a), Math.abs(b)), atol);
  }

  function judge(a, b, rtol, atol) {
    const d = Math.abs(a - b);
    return {
      exact: a === b,
      absOnly: d <= atol,
      relOnly: d <= rtol * Math.max(Math.abs(a), Math.abs(b)),
      combined: isClose(a, b, rtol, atol),
    };
  }

  // How many float32 values lie between a and b (both rounded to float32 first). -0 and +0 count as one value.
  const f32 = new Float32Array(1), i32 = new Int32Array(f32.buffer);
  function ordered(x) { f32[0] = x; const i = i32[0]; return i < 0 ? -(i & 0x7fffffff) : i; }
  function ulpF32(a, b) { return Math.abs(ordered(a) - ordered(b)); }

  // Deterministic numbers in [-1, 1): a small linear congruential generator, exact in float64.
  function lcg(seed, n) {
    const out = [];
    let s = seed;
    for (let i = 0; i < n; i++) { s = (s * 1103515245 + 12345) % 2147483648; out.push(s / 1073741824 - 1); }
    return out;
  }

  const SCENARIOS = [
    { id: 'tenths', a: 'forward', b: 'literal', literal: 0.3, values: () => [0.1, 0.2] },
    { id: 'swamp', a: 'forward', b: 'pairwise', values: () => [1e8, 1, -1e8, 1] },
    { id: 'drift', a: 'forward', b: 'pairwise', values: () => Array(1000).fill(0.1) },
    { id: 'dot', a: 'forward', b: 'pairwise', products: true, values: () => { const x = lcg(26, 256), y = lcg(2026, 256); return x.map((v, i) => [v, y[i]]); } },
    { id: 'nearzero', a: 'forward', b: 'reverse', values: () => [1, 2e-8, -1, 2e-8] },
  ];

  // Both computation paths of one scenario, plus a float64 reference of the rounded inputs.
  function runScenario(id, prec) {
    const s = SCENARIOS.find(x => x.id === id);
    if (!s) throw new Error('未知场景：' + id);
    let v = s.values();
    if (s.products) v = v.map(([x, y]) => rnd(rnd(x, prec) * rnd(y, prec), prec));
    const a = sum(v, s.a, prec);
    const b = s.b === 'literal' ? { value: rnd(s.literal, prec), partials: [] } : sum(v, s.b, prec);
    const ref = s.b === 'literal' ? s.literal : v.map(x => rnd(x, prec)).reduce((p, x) => p + x, 0);
    return { id, prec, n: v.length, values: v, a, b, ref };
  }

  /* ---------- a toy layer stack for mutation testing ---------- */
  const LAYERS = 48, K = 4;
  const TOL = { rtol: 1e-5, atol: 1e-6 };
  const MUTANTS = ['ok', 'w2', 'drop', 'stale'];
  const TESTS = ['smoke', 'weakUnit', 'strongUnit', 'diffExact', 'diffTol'];
  const f = Math.fround;
  // Router weights per layer (they sum to 1) and one scalar "expert" per slot, all exact rationals.
  function weights(l) { const raw = [0, 1, 2, 3].map(i => 1 + ((l * 7 + i * 3) % 5)); const t = raw.reduce((a, b) => a + b, 0); return raw.map(r => f(r / t)); }
  function expert(l, i) { return f((((l * 37 + i * 91) % 61) - 30) / 500); }

  // The weighted sum of expert outputs. `ref` and `ok` differ only in summation order.
  function combine(variant, parts, w) {
    const n = parts.length;
    let s = 0;
    if (variant === 'ok') { for (let i = n - 1; i >= 0; i--) s = f(s + f(w[i] * parts[i])); return s; }
    if (variant === 'w2') { for (let i = 0; i < n; i++) s = f(s + f(f(w[i] * w[i]) * parts[i])); return s; }
    if (variant === 'drop') { for (let i = 0; i < n - 1; i++) s = f(s + f(w[i] * parts[i])); return s; }
    for (let i = 0; i < n; i++) s = f(s + f(w[i] * parts[i]));
    return s;
  }

  // x <- x + combine(expert_i(x)) for 48 layers. `ok` adds each weighted expert straight into the residual,
  // last expert first: the same sum in another order. `stale` feeds layer 0's input to every layer.
  function runModel(variant) {
    if (variant !== 'ref' && !MUTANTS.includes(variant)) throw new Error('未知实现：' + variant);
    let x = 1;
    const x0 = x, trace = [x];
    for (let l = 0; l < LAYERS; l++) {
      const input = variant === 'stale' ? x0 : x, w = weights(l);
      const parts = Array.from({ length: K }, (_, i) => f(expert(l, i) * input));
      if (variant === 'ok') { for (let i = K - 1; i >= 0; i--) x = f(x + f(w[i] * parts[i])); }
      else x = f(x + combine(variant, parts, w));
      trace.push(x);
    }
    return { final: x, trace };
  }

  function runTests(variant) {
    if (!MUTANTS.includes(variant)) throw new Error('未知实现：' + variant);
    const got = runModel(variant).final, want = runModel('ref').final;
    const weak = combine(variant, [2], [1]);
    const strong = combine(variant, [1, 3], [f(0.7), f(0.3)]);
    return [
      { id: 'smoke', pass: Number.isFinite(got) && got !== 0 && Math.abs(got) < 1e6, got, want: null },
      { id: 'weakUnit', pass: weak === 2, got: weak, want: 2 },
      { id: 'strongUnit', pass: isClose(strong, 1.6, 1e-6, 1e-7), got: strong, want: 1.6 },
      { id: 'diffExact', pass: got === want, got, want },
      { id: 'diffTol', pass: isClose(got, want, TOL.rtol, TOL.atol), got, want },
    ];
  }

  const api = { sum, isClose, judge, ulpF32, lcg, SCENARIOS, runScenario, LAYERS, K, TOL, MUTANTS, TESTS, weights, expert, combine, runModel, runTests };
  root.VizMath = root.VizMath || {};
  root.VizMath.testing = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 27 widgets: summary statistics, a seeded benchmark session with a
   cold start, and a streamed request timeline. Every timing here is a teaching assumption, not a measurement. */
(function (root) {
  'use strict';

  function need(xs) { if (!Array.isArray(xs) || !xs.length) throw new Error('至少需要一个样本'); }
  function mean(xs) { need(xs); return xs.reduce((a, b) => a + b, 0) / xs.length; }
  function median(xs) {
    need(xs);
    const s = [...xs].sort((a, b) => a - b), h = s.length >> 1;
    return s.length % 2 ? s[h] : (s[h - 1] + s[h]) / 2;
  }
  // Nearest-rank percentile: sort, then take the ceil(p/100 * n)-th value. With n < 20, p95 is the maximum.
  function percentile(xs, p) {
    need(xs);
    if (!(p > 0 && p <= 100)) throw new Error('百分位必须在 (0, 100] 之间');
    const s = [...xs].sort((a, b) => a - b);
    return s[Math.ceil(p / 100 * s.length) - 1];
  }
  // Sample standard deviation (divides by n - 1); 0 for a single sample.
  function stdev(xs) {
    need(xs);
    if (xs.length < 2) return 0;
    const mu = mean(xs);
    return Math.sqrt(xs.reduce((a, x) => a + (x - mu) ** 2, 0) / (xs.length - 1));
  }
  function summarize(xs) {
    return { n: xs.length, mean: mean(xs), median: median(xs), p95: percentile(xs, 95), min: Math.min(...xs), max: Math.max(...xs), sd: stdev(xs) };
  }

  // mulberry32: a small seeded generator, so a "random" session can be replayed exactly.
  function rng(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  /* ---------- a benchmark session: A (true 100 ms) against B (true 95 ms) ---------- */
  const TRUE_MS = { A: 100, B: 95 };
  const TRUE_GAP = (TRUE_MS.A - TRUE_MS.B) / TRUE_MS.A * 100;
  const JITTER = 0.04, OUTLIER_P = 0.08, OUTLIER_X = 2.5, COLD_RUNS = 3, COLD_PEAK = 1.8;
  // The machine warms up once per session: run g (0-based, counted over A and B together) is slowed by this factor.
  function coldFactor(g) { return g < COLD_RUNS ? 1 + (COLD_PEAK - 1) * (COLD_RUNS - g) / COLD_RUNS : 1; }

  function runSession({ n, warm, order, seed }) {
    if (!Number.isInteger(n) || n < 1) throw new Error('每组至少跑 1 次');
    if (!Number.isInteger(warm) || warm < 0) throw new Error('预热次数必须是非负整数');
    if (order !== 'sequential' && order !== 'interleaved') throw new Error('未知的运行顺序：' + order);
    const per = n + warm, plan = [];
    if (order === 'sequential') { for (let i = 0; i < per; i++) plan.push('A'); for (let i = 0; i < per; i++) plan.push('B'); }
    else for (let i = 0; i < per; i++) plan.push('A', 'B');
    const r = rng(seed), seen = { A: 0, B: 0 };
    const runs = plan.map((cfg, g) => {
      const jitter = 1 + JITTER * (2 * r() - 1), outlier = r() < OUTLIER_P;
      const ms = TRUE_MS[cfg] * jitter * coldFactor(g) * (outlier ? OUTLIER_X : 1);
      const k = seen[cfg]++;
      return { cfg, g, k, ms, cold: g < COLD_RUNS, outlier, warmup: k < warm };
    });
    const pickMs = cfg => runs.filter(x => x.cfg === cfg && !x.warmup).map(x => x.ms);
    const A = summarize(pickMs('A')), B = summarize(pickMs('B'));
    const gap = (a, b) => (a - b) / a * 100;
    return { runs, A, B, gapMedian: gap(A.median, B.median), gapMean: gap(A.mean, B.mean), gapP95: gap(A.p95, B.p95) };
  }

  /* ---------- one streamed request ---------- */
  const PREFILL_MS = 800, STEP_MS = 25, QUEUE_MS = 1500, MAX_DRAFT = 3, WINDOW_MS = 2000, MIN_SPAN_MS = 250;
  // queue: requests ahead in a FIFO; accept: chance each extra drafted token is accepted (they stop at the first miss).
  function timeline({ n, queue, accept, seed }) {
    if (!Number.isInteger(n) || n < 1) throw new Error('至少输出 1 个 token');
    const r = rng(seed), tStart = queue * QUEUE_MS, tFirst = tStart + PREFILL_MS, tokens = [tFirst];
    let t = tFirst;
    while (tokens.length < n) {
      t += STEP_MS;
      let got = 1;
      while (got <= MAX_DRAFT && r() < accept) got++;
      for (let i = 0; i < got && tokens.length < n; i++) tokens.push(t);
    }
    return { n, queue, accept, tSend: 0, tStart, tFirst, tokens, tEnd: tokens[tokens.length - 1] };
  }

  function rates(tl) {
    const span = tl.tokens[tl.tokens.length - 1] - tl.tFirst;
    return {
      ttft: tl.tFirst - tl.tSend,
      e2e: tl.n / ((tl.tEnd - tl.tSend) / 1000),
      perDecode: span > 0 ? tl.n / (span / 1000) : null,
      perGap: tl.n > 1 && span > 0 ? (tl.n - 1) / (span / 1000) : null,
      span,
    };
  }

  // Live meter, version 1: tokens so far divided by time since the first token. Spikes right after it.
  function meterMean(tl, now) {
    if (now <= tl.tFirst) return null;
    return tl.tokens.filter(x => x <= now).length / ((now - tl.tFirst) / 1000);
  }
  // Live meter, version 2: tokens in the last 2 s over the window span, floored at 0.25 s.
  function meterWindow(tl, now) {
    if (now < tl.tFirst) return null;
    const count = tl.tokens.filter(x => x <= now && x > now - WINDOW_MS).length;
    const span = Math.max(Math.min(WINDOW_MS, now - tl.tFirst), MIN_SPAN_MS);
    return count / (span / 1000);
  }

  const api = { mean, median, percentile, stdev, summarize, rng, TRUE_MS, TRUE_GAP, JITTER, OUTLIER_P, OUTLIER_X, COLD_RUNS, COLD_PEAK, coldFactor, runSession,
    PREFILL_MS, STEP_MS, QUEUE_MS, MAX_DRAFT, WINDOW_MS, MIN_SPAN_MS, timeline, rates, meterMean, meterWindow };
  root.VizMath = root.VizMath || {};
  root.VizMath.bench = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the chapter 28 widgets: a week-by-week project plan and the course rubric.
   The plan is a teaching model: one cell of work = one week, no parallel work. */
(function (root) {
  'use strict';
  const FEATURES = ['f1', 'f2', 'f3', 'f4'];
  const STAGES = ['code', 'test', 'wire', 'evidence'];

  // horizontal: finish each stage for every feature before the next stage.
  // vertical: take one feature through all four stages before starting the next.
  // hidden: the first time a feature is wired into the main path, an interface assumption turns out wrong,
  //         and every feature whose code already exists needs one week of rework.
  function plan(strategy, budget, hidden) {
    if (strategy !== 'horizontal' && strategy !== 'vertical') throw new Error('未知的做法：' + strategy);
    if (!Number.isInteger(budget) || budget < 0) throw new Error('周数必须是非负整数');
    const queue = [];
    if (strategy === 'horizontal') STAGES.forEach(s => FEATURES.forEach(f => queue.push({ feature: f, stage: s })));
    else FEATURES.forEach(f => STAGES.forEach(s => queue.push({ feature: f, stage: s })));
    const done = Object.fromEntries(FEATURES.map(f => [f, new Set()]));
    const weeks = [];
    let surprised = false, totalNeeded = 0, firstEvidence = null, reworkAll = 0;
    // Expand the queue once to know the full cost, then cut it at the budget.
    const full = [];
    const coded = new Set();
    for (const task of queue) {
      full.push(task);
      if (task.stage === 'code') coded.add(task.feature);
      if (hidden && !surprised && task.stage === 'wire') {
        surprised = true;
        FEATURES.filter(f => coded.has(f)).forEach(f => { full.push({ feature: f, stage: 'rework' }); reworkAll++; });
      }
    }
    totalNeeded = full.length;
    let rework = 0;
    full.slice(0, budget).forEach((task, i) => {
      weeks.push({ week: i + 1, feature: task.feature, stage: task.stage });
      if (task.stage === 'rework') rework++;
      else done[task.feature].add(task.stage);
      if (task.stage === 'evidence' && firstEvidence === null) firstEvidence = i + 1;
    });
    const status = {};
    FEATURES.forEach(f => { let s = 'none'; for (const st of STAGES) { if (done[f].has(st)) s = st; else break; } status[f] = s; });
    const complete = FEATURES.filter(f => status[f] === 'evidence').length;
    return { strategy, budget, hidden, weeks, status, complete, rework, reworkAll, firstEvidence, totalNeeded };
  }

  /* ---------- the course rubric (100 points) ---------- */
  const RUBRIC = [
    { id: 'theory', max: 20, items: [{ id: 't-formula', pts: 8 }, { id: 't-deps', pts: 6 }, { id: 't-hand', pts: 6 }] },
    { id: 'source', max: 20, items: [{ id: 's-pin', pts: 8 }, { id: 's-history', pts: 6 }, { id: 's-contract', pts: 6 }] },
    { id: 'impl', max: 25, items: [{ id: 'i-run', pts: 7 }, { id: 'i-oracle', pts: 6 }, { id: 'i-mutant', pts: 6 }, { id: 'i-edge', pts: 6 }] },
    { id: 'experiment', max: 20, items: [{ id: 'x-ab', pts: 6 }, { id: 'x-raw', pts: 5 }, { id: 'x-gate', pts: 5 }, { id: 'x-fail', pts: 4 }] },
    { id: 'expr', max: 15, items: [{ id: 'e-env', pts: 5 }, { id: 'e-repro', pts: 5 }, { id: 'e-limits', pts: 5 }] },
  ];
  const RED_LINES = { simAsReal: 'experiment', stateLeak: 'impl' };

  // checked: Set of item ids; red: Set of red-line ids. A red line sets its dimension to zero.
  function score(checked, red) {
    const known = new Set(RUBRIC.flatMap(d => d.items.map(i => i.id)));
    for (const id of checked) if (!known.has(id)) throw new Error('未知的评分项：' + id);
    const zeroed = new Set([...red].map(r => RED_LINES[r]).filter(Boolean));
    const byDim = RUBRIC.map(d => {
      const raw = d.items.filter(i => checked.has(i.id)).reduce((a, i) => a + i.pts, 0);
      return { id: d.id, max: d.max, raw, got: zeroed.has(d.id) ? 0 : raw, zeroed: zeroed.has(d.id) };
    });
    const total = byDim.reduce((a, d) => a + d.got, 0);
    // Weakest: lowest share of its points; ties go to the dimension with more points at stake.
    const weakest = [...byDim].sort((a, b) => a.got / a.max - b.got / b.max || b.max - a.max)[0].id;
    return { byDim, total, weakest };
  }

  const api = { FEATURES, STAGES, plan, RUBRIC, RED_LINES, score };
  root.VizMath = root.VizMath || {};
  root.VizMath.project = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepInfer "determinism" page widgets.
   Teaching models only, not DeepInfer kernels:
   1. one row of 64 float32 products, reduced in a number of chunks that depends on the batch size
      (a toy split-reduction kernel), or in a fixed number of chunks (the batch-invariant idea);
   2. a token mask for the regex [A-Z]{2}-[0-9]{3} over a 12-token toy vocabulary, packed 32 tokens per
      int32 word like the structured-output bitmask in DeepInfer. */
(function (root) {
  'use strict';
  const f = Math.fround;

  /* ---------- 1. batch shape and reduction order ---------- */
  const N = 64;          // values in one row (one logit = a dot product of 64 products)
  const UNITS = 16;      // compute units of the toy GPU
  const BI_SPLITS = 4;   // chunk count in batch-invariant mode: fixed, whatever the batch size
  const SEED = 7;        // the default row; chosen so that all five chunk counts give five different sums
  const RIVAL = f(5.5485552); // the score of the other candidate token: sits between the variants of SEED 7

  // Deterministic uniform numbers in [0, 1): a 32-bit linear congruential generator.
  function lcg(seed, n) {
    let s = seed >>> 0;
    const out = [];
    for (let i = 0; i < n; i++) { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; out.push(s / 4294967296); }
    return out;
  }

  // One row of N float32 values with mixed signs and magnitudes from 0.01 to 10.
  function row(seed = SEED) {
    if (!Number.isInteger(seed) || seed < 0) throw new Error('seed 必须是非负整数');
    const u = lcg(seed, 2 * N), v = [];
    for (let i = 0; i < N; i++) v.push(f((u[2 * i + 1] < 0.5 ? -1 : 1) * Math.pow(10, -2 + 3 * u[2 * i])));
    return v;
  }

  // The toy kernel: with few rows in the batch it splits each row into more chunks, so every unit has work.
  // The chunk count is the largest power of two with batch × chunks ≤ UNITS (at least 1, at most UNITS).
  // In batch-invariant mode the chunk count is fixed.
  function splitsFor(batch, invariant) {
    if (!Number.isInteger(batch) || batch < 1) throw new Error('批大小必须是正整数');
    if (invariant) return BI_SPLITS;
    let s = 1;
    while (s * 2 * batch <= UNITS && s < UNITS) s *= 2;
    return s;
  }

  // Each chunk is summed left to right in float32; the chunk sums are then added pairwise, also in float32.
  function reduce(values, splits) {
    if (!Number.isInteger(splits) || splits < 1 || values.length % splits) throw new Error('段数必须整除元素个数');
    const len = values.length / splits, parts = [];
    for (let k = 0; k < splits; k++) {
      let s = 0;
      for (let i = k * len; i < (k + 1) * len; i++) s = f(s + values[i]);
      parts.push(s);
    }
    let level = parts.slice();
    while (level.length > 1) {
      const next = [];
      for (let i = 0; i < level.length; i += 2) next.push(i + 1 < level.length ? f(level[i] + level[i + 1]) : level[i]);
      level = next;
    }
    return { value: level[0], parts };
  }

  // The sum of the same float32 inputs in float64: a reference, not "the" float32 answer.
  function exactSum(values) { return values.reduce((a, b) => a + b, 0); }

  // Bits of a float32 as 8 hex digits, and the distance in float32 steps (ULP) between two float32 values.
  const f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer), i32 = new Int32Array(f32.buffer);
  function hexF32(x) { f32[0] = x; return u32[0].toString(16).padStart(8, '0'); }
  function ordered(x) { f32[0] = x; const i = i32[0]; return i < 0 ? -(i & 0x7fffffff) : i; }
  function ulpF32(a, b) { return Math.abs(ordered(a) - ordered(b)); }

  // Greedy choice between two candidate tokens: 甲 scores this row's sum, 乙 scores RIVAL.
  function pickToken(value, rival = RIVAL) { return value > rival ? 0 : 1; }

  // Share of the UNITS that hold a chunk of work.
  function occupancy(batch, splits) { return Math.min(UNITS, batch * splits) / UNITS; }

  // Every batch size from 1 to maxBatch for one row and one mode.
  function sweep(invariant, maxBatch = UNITS, seed = SEED) {
    const v = row(seed);
    const rows = [];
    for (let b = 1; b <= maxBatch; b++) {
      const splits = splitsFor(b, invariant), r = reduce(v, splits);
      rows.push({ batch: b, splits, value: r.value, token: pickToken(r.value), occupancy: occupancy(b, splits) });
    }
    return { rows, distinct: [...new Set(rows.map(r => r.value))].length };
  }

  /* ---------- 2. a token mask for a regex ---------- */
  const PATTERN = '[A-Z]{2}-[0-9]{3}';
  const CLASSES = ['A-Z', 'A-Z', '-', '0-9', '0-9', '0-9'];
  const EOS = '<eos>';
  // Toy vocabulary: id = index. The model "wants" to tell a story (the Chinese tokens score highest).
  const VOCAB = ['从前', '冰箱', '，', 'AB', 'Q', 'Z-', '-', '12', '7', '345', 'A1', EOS];
  const BASE = [3.0, 2.9, 2.8, 1.2, 1.5, 1.6, 0.4, 1.1, 0.8, 1.3, 1.4, 0.2];
  const STORY = [0, 1, 2]; // the story token that gets a +2 bonus at step s is STORY[s % 3]

  function charOk(cls, ch) {
    if (cls === 'A-Z') return ch >= 'A' && ch <= 'Z';
    if (cls === '0-9') return ch >= '0' && ch <= '9';
    return ch === cls;
  }

  // State = how many characters of the pattern are already written (0..6), or -1 once EOS is written.
  // Returns the new state, or null if the token breaks the pattern.
  function advance(state, tokenId) {
    const tok = VOCAB[tokenId];
    if (tok === undefined) throw new Error('未知的 token：' + tokenId);
    if (state < 0) return null;
    if (tok === EOS) return state === CLASSES.length ? -1 : null;
    let s = state;
    for (const ch of tok) {
      if (s >= CLASSES.length || !charOk(CLASSES[s], ch)) return null;
      s++;
    }
    return s;
  }

  function allowed(state) { return VOCAB.map((_, id) => advance(state, id) !== null); }

  // Pack the allowed set like the DeepInfer bitmask: bit (id & 31) of word (id >> 5). Words as unsigned numbers.
  function packMask(allow) {
    const words = new Array(Math.ceil(allow.length / 32)).fill(0);
    allow.forEach((ok, id) => { if (ok) words[id >> 5] = (words[id >> 5] | (1 << (id & 31))) >>> 0; });
    return words;
  }

  function scores(step) { return BASE.map((b, id) => b + (id === STORY[step % STORY.length] ? 2 : 0)); }

  // One greedy step. With the mask, a blocked token's score becomes -Infinity before the argmax.
  function stepGreedy(state, step, constrained) {
    const raw = scores(step), allow = constrained ? allowed(state) : VOCAB.map(() => true);
    const masked = raw.map((s, id) => (allow[id] ? s : -Infinity));
    let best = 0;
    for (let id = 1; id < masked.length; id++) if (masked[id] > masked[best]) best = id;
    const next = constrained ? advance(state, best) : state;
    return { raw, allow, masked, token: best, next, words: packMask(allow) };
  }

  // Greedy decoding until EOS or maxSteps.
  function runGreedy(constrained, maxSteps = 6) {
    let state = 0, text = '';
    const steps = [];
    for (let step = 0; step < maxSteps; step++) {
      const r = stepGreedy(state, step, constrained);
      steps.push(r);
      if (VOCAB[r.token] === EOS) { state = -1; break; }
      text += VOCAB[r.token];
      state = r.next;
    }
    return { text, steps, finished: state === -1 };
  }

  const api = {
    N, UNITS, BI_SPLITS, SEED, RIVAL, lcg, row, splitsFor, reduce, exactSum, hexF32, ulpF32, pickToken, occupancy, sweep,
    PATTERN, CLASSES, EOS, VOCAB, BASE, advance, allowed, packMask, scores, stepGreedy, runGreedy,
  };
  root.VizMath = root.VizMath || {};
  root.VizMath.diDeterminism = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure data behind the DeepInfer overview widget: the blocks of DeepSeek's production
   inference system, whether each one ships in the open-source release, and the order a
   request visits them. Teaching model, not DeepInfer code.
   Blocks and arrows follow doc/images/architecture_overview.png and doc/inference_deployment_qa.md
   at DeepInfer a679bb86; release status follows README.md L38-L42 and the repository tree. */
(function (root) {
  'use strict';
  // open: the code is in this release. partial: the engine code is in, the glue that runs it as a
  // separate service is not. separate: published in another repository. closed: described only.
  const STATUS = ['open', 'partial', 'separate', 'closed'];
  const PAGES = ['overview', 'wide-ep', 'pd-kv', 'spec-sched', 'determinism'];

  // kind 'lb' marks the four load balancers that the Q&A doc names (L33).
  const BLOCKS = [
    { id: 'recipe', kind: 'io', status: 'separate', page: 'overview', chapters: ['23'] },
    { id: 'entry', kind: 'io', status: 'closed', page: 'pd-kv', chapters: ['23', '25'] },
    { id: 'vlb', kind: 'lb', status: 'closed', page: 'wide-ep', chapters: ['25'] },
    { id: 'plb', kind: 'lb', status: 'closed', page: 'wide-ep', chapters: ['16', '25'] },
    { id: 'dlb', kind: 'lb', status: 'closed', page: 'wide-ep', chapters: ['17', '25'] },
    { id: 've', kind: 'service', status: 'partial', page: 'pd-kv', chapters: ['20'] },
    { id: 'prefill', kind: 'service', status: 'partial', page: 'pd-kv', chapters: ['16', '21'] },
    { id: 'decode', kind: 'service', status: 'partial', page: 'spec-sched', chapters: ['18', '25'] },
    { id: 'eplb', kind: 'lb', status: 'open', page: 'wide-ep', chapters: ['10', '12'] },
    { id: 'kv', kind: 'storage', status: 'closed', page: 'pd-kv', chapters: ['17', '20'] },
  ];

  // One request, step by step: the blocks that are active in each step.
  // Step IMAGE_STEP (the vision encoder) only happens when the request carries images.
  const PATH = [
    ['recipe'],
    ['entry', 'kv'],
    ['plb'],
    ['vlb', 've'],
    ['prefill', 'kv', 'eplb'],
    ['dlb', 'decode'],
    ['decode', 'eplb', 'kv'],
    ['entry', 'recipe'],
  ];

  const IMAGE_STEP = 3;

  const byId = id => BLOCKS.find(b => b.id === id);

  function countByStatus(blocks = BLOCKS) {
    const out = Object.fromEntries(STATUS.map(s => [s, 0]));
    for (const b of blocks) {
      if (!(b.status in out)) throw new Error('unknown status ' + b.status);
      out[b.status]++;
    }
    return out;
  }

  // Load balancers whose code is in this release, out of all load balancers.
  function balancersOpen(blocks = BLOCKS) {
    const lbs = blocks.filter(b => b.kind === 'lb');
    return { open: lbs.filter(b => b.status === 'open').length, total: lbs.length };
  }

  // Distinct blocks a request touches, in first-visit order. A text-only request skips the image step.
  function visited(path = PATH, { images = true } = {}) {
    const seen = [];
    path.forEach((step, i) => { if (images || i !== IMAGE_STEP) for (const id of step) if (!seen.includes(id)) seen.push(id); });
    return seen;
  }

  const api = { STATUS, PAGES, BLOCKS, PATH, IMAGE_STEP, byId, countByStatus, balancersOpen, visited };
  root.VizMath = root.VizMath || {};
  root.VizMath.diOverview = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepInfer page "pd-kv" (P/D split and the KV cache store).
   Teaching model, not DeepInfer code. Constants come from DeepInfer at commit a679bb86:
   - 128-token blocks: deepinfer/model_executor/model_metadata_utils.py (resolved_tokens_per_block)
     and deepinfer/worker/cache_engine.py (KVSTORE_GRAIN).
   - backtracking = max(raw, nextn + 1), nextn defaults to 5: deepinfer/environ.py.
   - 528 B MXFP8 and 288 B FP4 token records: deepinfer/model_executor/layers/tilelang_ops/cache_common.py.
   - the 128-token SWA window, the 20 stored layers and L - 134 come from doc/inference_deployment_qa.md.
   Prefill step latencies are read by eye from doc/images/prefill_pareto.png (EP4DP4, 4 SM100 GPUs). */
(function (root) {
  'use strict';
  const BLOCK = 128;
  const WINDOW = 128;
  const NEXTN = 5;
  const backtrack = (raw = 0, nextn = NEXTN) => Math.max(raw, nextn + 1);
  // DEEPINFER_YOCO_PREFILL_KEEP_TOKENS must be at least window + backtracking.
  const keepMin = (window = WINDOW, nextn = NEXTN, raw = 0) => window + backtrack(raw, nextn);
  const RESERVE = keepMin();   // 134: the Q&A caps a hit at L - 134
  const STORE_PER_GPU_TB = 14.4;   // Q&A: about 14.4 TB logical KV storage per online GPU

  // Bytes of one token record: quantized data plus one scale per group.
  function tokenRecordBytes(elements, bitsPerElement, elementsPerScale, scaleBytes) {
    return elements * bitsPerElement / 8 + Math.ceil(elements / elementsPerScale) * scaleBytes;
  }
  const MXFP8_BYTES = tokenRecordBytes(512, 8, 32, 1);   // 528
  const FP4_BYTES = tokenRecordBytes(512, 4, 16, 1);     // 288

  const alignUp = (n, a) => Math.ceil(n / a) * a;
  // Persisted SWA state of one sequence: stored layers x ring tokens x bytes, each layer padded to 32 B.
  function swaStateBytes(layers = 20, tokens = RESERVE, bytesPerToken = MXFP8_BYTES) {
    return layers * alignUp(tokens * bytesPerToken, 32);
  }

  function checkLen(L) { if (!Number.isInteger(L) || L < 1) throw new Error('上下文长度必须是正整数'); }

  // The hit policy of the Q&A: cap at L - 134, round down to a 128-token block, back off one block when SWA KV is missing.
  function hitLength(L, ratio, swaHit = true) {
    checkLen(L);
    if (!(ratio >= 0 && ratio <= 1)) throw new Error('命中比例必须在 0 到 1 之间');
    const cap = Math.max(0, L - RESERVE);
    const wanted = Math.floor(L * ratio);
    const L1 = Math.floor(Math.min(wanted, cap) / BLOCK) * BLOCK;
    const hit = swaHit ? L1 : Math.max(0, L1 - BLOCK);
    return { cap, wanted, L1, hit, replay: L1 - hit, suffix: L - L1, compute: L - hit };
  }

  // Time to first token spent on prefill, with and without the hit. Reading and computing do not overlap here,
  // so the hit time is an upper bound; the Q&A says the real system overlaps them layer by layer.
  function hitTrade({ L, ratio, swaHit = true, prefillTps, readGBps, kvKiB }) {
    if (!(prefillTps > 0) || !(readGBps > 0) || !(kvKiB > 0)) throw new Error('吞吐、带宽和每 token 字节数都必须大于零');
    const h = hitLength(L, ratio, swaHit);
    const bpt = kvKiB * 1024;
    const ms = tokens => tokens / prefillTps * 1e3;
    const missMs = ms(L);
    const loadMs = h.hit * bpt / (readGBps * 1e9) * 1e3;
    const computeMs = ms(h.compute);
    const hitMs = loadMs + computeMs;
    const storedBytes = h.hit * bpt;
    return {
      ...h, missMs, loadMs, computeMs, hitMs,
      replayMs: ms(h.replay), suffixMs: ms(h.suffix),
      savedMs: missMs - hitMs, gpuSavedMs: ms(h.hit),
      breakEvenKiB: readGBps * 1e9 / prefillTps / 1024,
      storedBytes, sessionsPerGpu: storedBytes > 0 ? STORE_PER_GPU_TB * 1e12 / storedBytes : Infinity,
    };
  }

  // Prefill step latency (ms) per prefill batch size (tokens per DP rank), read from the README chart.
  const PREFILL_POINTS = [
    { tokens: 4096, ms: 68 }, { tokens: 8192, ms: 114 }, { tokens: 16384, ms: 200 },
    { tokens: 32768, ms: 376 }, { tokens: 65536, ms: 731 },
  ];
  // Decode step: 3.25 tokens per step (README decode chart, nextn = 3) / about 246 tokens/s per user at 64 requests per rank.
  const DECODE_MS = 13;
  const PREFILL_INTERVAL = 70;   // DEEPINFER_PREFILL_ATTEMPT_INTERVAL default

  /* Busy-server timeline. mixed: one GPU group runs `interval` decode steps, then one prefill step that stalls decode.
     split: a prefill lane runs prefill steps back to back; a decode lane runs decode steps back to back.
     A tracked request arrives at arrivalMs and rides the first prefill step that starts at or after it. */
  function timeline({ mode, decodeMs = DECODE_MS, prefillMs, interval = PREFILL_INTERVAL, horizonMs = 3000, arrivalMs = 0 }) {
    if (mode !== 'mixed' && mode !== 'split') throw new Error('mode 必须是 mixed 或 split');
    if (!(decodeMs > 0) || !(prefillMs > 0) || !Number.isInteger(interval) || interval < 1) throw new Error('参数无效');
    const segments = [], ticks = [];
    let tracked = null;
    const ride = (start, end) => { if (!tracked && start >= arrivalMs) tracked = { start, end, ttft: end - arrivalMs }; };
    if (mode === 'mixed') {
      let t = 0, k = 0;
      while (t < horizonMs) {
        if (k === interval) { segments.push({ lane: 'gpu', kind: 'prefill', start: t, end: t + prefillMs }); ride(t, t + prefillMs); t += prefillMs; k = 0; }
        else { segments.push({ lane: 'gpu', kind: 'decode', start: t, end: t + decodeMs }); t += decodeMs; ticks.push(t); k++; }
      }
    } else {
      for (let t = 0; t < horizonMs; t += prefillMs) { segments.push({ lane: 'p', kind: 'prefill', start: t, end: t + prefillMs }); ride(t, t + prefillMs); }
      for (let t = 0; t < horizonMs; t += decodeMs) { segments.push({ lane: 'd', kind: 'decode', start: t, end: t + decodeMs }); ticks.push(t + decodeMs); }
      // A request arriving late in the horizon still gets the next step after it.
      if (!tracked) { const start = Math.ceil(arrivalMs / prefillMs) * prefillMs; tracked = { start, end: start + prefillMs, ttft: start + prefillMs - arrivalMs }; }
    }
    if (!tracked) { // mixed: the next prefill point lies beyond the horizon
      const cycle = interval * decodeMs + prefillMs, n = Math.floor(arrivalMs / cycle);
      let start = n * cycle + interval * decodeMs;
      if (start < arrivalMs) start += cycle;
      tracked = { start, end: start + prefillMs, ttft: start + prefillMs - arrivalMs };
    }
    const gaps = ticks.slice(1).map((x, i) => x - ticks[i]);
    return { segments, ticks, tracked, maxGap: Math.max(...gaps), meanGap: gaps.reduce((a, b) => a + b, 0) / gaps.length };
  }

  // Share of time the mixed GPU group spends decoding, over whole cycles: a / (a + p).
  function decodeShare({ decodeMs = DECODE_MS, prefillMs, interval = PREFILL_INTERVAL }) {
    const a = interval * decodeMs;
    return a / (a + prefillMs);
  }

  /* Mean TTFT for an arrival spread evenly over one cycle of a busy server.
     mixed: decode phase a = interval * decodeMs, then a prefill of p. Arriving at x < a waits a - x, then p.
     Arriving during the prefill waits for the next cycle. Integrating gives (a^2/2 + 2pa + 1.5p^2) / (a + p).
     split: the prefill lane is always busy, so the wait is half a step on average, then one step: 1.5 p. */
  function meanTtft(mode, { decodeMs = DECODE_MS, prefillMs, interval = PREFILL_INTERVAL }) {
    const p = prefillMs;
    if (mode === 'split') return 1.5 * p;
    const a = interval * decodeMs;
    return (a * a / 2 + 2 * p * a + 1.5 * p * p) / (a + p);
  }

  /* Causal attention work of splitting one sequence of n tokens over cp ranks.
     The sequence is cut into 2 * cp equal chunks. Naive: rank r takes chunks 2r and 2r + 1.
     Mirror (DeepInfer "balanced CP"): rank r takes chunks r and 2cp - 1 - r. Work of a row at position t is t + 1 keys. */
  function cpBalance(n, cp) {
    if (!Number.isInteger(n) || n < 1 || !Number.isInteger(cp) || cp < 1) throw new Error('参数无效');
    const parts = 2 * cp, s = Math.ceil(n / parts);
    const work = i => { const lo = i * s, hi = Math.min((i + 1) * s, n); if (hi <= lo) return 0; return (hi * (hi + 1) - lo * (lo + 1)) / 2; };
    const naive = [], mirror = [];
    for (let r = 0; r < cp; r++) { naive.push(work(2 * r) + work(2 * r + 1)); mirror.push(work(r) + work(parts - 1 - r)); }
    const imb = a => Math.max(...a) / (a.reduce((x, y) => x + y, 0) / a.length);
    return { naive, mirror, naiveImbalance: imb(naive), mirrorImbalance: imb(mirror) };
  }

  const api = {
    BLOCK, WINDOW, NEXTN, RESERVE, STORE_PER_GPU_TB, MXFP8_BYTES, FP4_BYTES, PREFILL_POINTS, DECODE_MS, PREFILL_INTERVAL,
    backtrack, keepMin, tokenRecordBytes, swaStateBytes, hitLength, hitTrade, timeline, decodeShare, meanTtft, cpBalance,
  };
  root.VizMath = root.VizMath || {};
  root.VizMath.diPdKv = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepInfer spec-sched widgets. Teaching models, not DeepInfer kernels.
   - timeline(): a one-step-ahead CPU/GPU pipeline, the shape of deepinfer/worker/worker.py execute_model_step.
   - varlen(): the budget search of csrc/engine/mtp_varlen.hpp MTPVarlen::schedule. The step time of q tokens is
     looked up at the smallest captured CUDA graph >= q (sizes 1, 2, 4, then every 8, as in
     deepinfer/worker/cuda_graph_runner.py build_graph_batch_sizes), so it is a staircase: T(q) = t0 + t1 * graph(q).
     A straight line in graph size stands in for the profiled per-graph curve. One list of rates is used for both
     the budget and the split; the engine uses rates one round older for the budget.
   - tau(): the decode accounting of examples/sweep/plot_pareto.py (tau = 1 + nextn * a). */
(function (root) {
  'use strict';

  const pos = (x, name) => { if (!(x > 0) || !Number.isFinite(x)) throw new Error(name + ' 必须大于零'); };

  // CPU block k prepares step k (post-process of the previous step + schedule of this one), GPU block k runs it.
  // sync: the GPU starts step k only after the CPU block; the CPU starts block k only after GPU step k-1 ends.
  // async: the CPU may run one step ahead, so block k may start once GPU step k-1 has started.
  function timeline({ cpuMs, gpuMs, steps, mode }) {
    pos(cpuMs, 'CPU 时间'); pos(gpuMs, 'GPU 时间');
    if (!Number.isInteger(steps) || steps < 1) throw new Error('步数必须是正整数');
    if (mode !== 'sync' && mode !== 'async') throw new Error('mode 只能是 sync 或 async');
    const cpu = [], gpu = [];
    for (let k = 0; k < steps; k++) {
      let start;
      if (k === 0) start = 0;
      else if (mode === 'sync') start = gpu[k - 1].end;
      else start = Math.max(cpu[k - 1].end, gpu[k - 1].start);
      const c = { k, start, end: start + cpuMs };
      const gStart = Math.max(c.end, k ? gpu[k - 1].end : 0);
      cpu.push(c);
      gpu.push({ k, start: gStart, end: gStart + gpuMs });
    }
    const total = gpu[steps - 1].end;
    return {
      cpu, gpu, total,
      period: mode === 'sync' ? cpuMs + gpuMs : Math.max(cpuMs, gpuMs),
      gpuIdle: total - steps * gpuMs,
    };
  }

  // Steady-state comparison of the two loops for one step.
  function compare(cpuMs, gpuMs) {
    pos(cpuMs, 'CPU 时间'); pos(gpuMs, 'GPU 时间');
    const syncP = cpuMs + gpuMs, asyncP = Math.max(cpuMs, gpuMs);
    return { syncPeriod: syncP, asyncPeriod: asyncP, speedup: syncP / asyncP, syncUtil: gpuMs / syncP, asyncUtil: gpuMs / asyncP };
  }

  // Confidence of draft j is conditional on drafts 1..j-1 being accepted, so a draft is useful with the running product.
  function cumulative(rates) {
    let acc = 1;
    return rates.map(p => {
      if (!(p >= 0 && p <= 1)) throw new Error('置信度必须在 0 到 1 之间');
      acc *= p;
      return acc;
    });
  }

  // Expected tokens committed by one request that verifies its first k drafts: 1 + c1 + ... + ck.
  function expectedTokens(rates, k) {
    return 1 + cumulative(rates).slice(0, k).reduce((a, b) => a + b, 0);
  }

  // Smallest captured graph that holds q tokens (interval 8, no upper cap in this teaching model).
  function graphSize(q) {
    if (!Number.isInteger(q) || q < 1) throw new Error('token 数必须是正整数');
    if (q <= 4) return q <= 1 ? 1 : q <= 2 ? 2 : 4;
    return Math.ceil(q / 8) * 8;
  }
  const stepTime = (q, { t0, t1 }) => t0 + t1 * graphSize(q);

  // All (cumulative rate, request) pairs, highest first; equal rates keep the lower request first.
  function ranked(conf) {
    const all = [];
    conf.forEach((row, i) => cumulative(row).forEach((c, j) => all.push({ c, i, j })));
    return all.sort((a, b) => b.c - a.c || a.i - b.i || a.j - b.j);
  }

  // Hand totalQ tokens out: one golden token per request, then the extra ones by global rank.
  function distribute(conf, totalQ) {
    const q = conf.map(() => 1);
    ranked(conf).slice(0, totalQ - conf.length).forEach(x => { q[x.i] += 1; });
    return q;
  }

  // Try every budget from "golden tokens only" to "all drafts"; keep the first one with the best expected tokens per ms.
  function varlen(conf, cost) {
    if (!conf.length) throw new Error('至少要有一个请求');
    const order = ranked(conf), n = conf.length;
    let expected = n, best = { totalQ: n, expected: n, timeMs: stepTime(n, cost), graph: graphSize(n) };
    best.throughput = best.expected / best.timeMs;
    order.forEach((x, idx) => {
      expected += x.c;
      const totalQ = n + idx + 1, timeMs = stepTime(totalQ, cost), throughput = expected / timeMs;
      if (throughput > best.throughput) best = { totalQ, expected, timeMs, throughput, graph: graphSize(totalQ) };
    });
    return { ...best, seqlensQ: distribute(conf, best.totalQ) };
  }

  // Fixed length: every request verifies all of its drafts.
  function fixed(conf, cost) {
    const n = conf.length, totalQ = conf.reduce((s, row) => s + 1 + row.length, 0);
    const expected = conf.reduce((s, row) => s + expectedTokens(row, row.length), 0);
    const timeMs = stepTime(totalQ, cost);
    return { totalQ, expected, timeMs, throughput: expected / timeMs, seqlensQ: conf.map(row => 1 + row.length), graph: graphSize(totalQ) };
  }

  // Seeded teaching confidences: each request has its own level, later positions a little lower.
  function presetConfidences(nReq, nextn, seed) {
    let s = (seed >>> 0) || 1;
    const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    const out = [];
    for (let i = 0; i < nReq; i++) {
      const level = 0.45 + 0.52 * rnd();
      const row = [];
      for (let j = 0; j < nextn; j++) row.push(Math.round(Math.min(0.98, Math.max(0.05, level - 0.04 * j + 0.08 * (rnd() - 0.5))) * 100) / 100);
      out.push(row);
    }
    return out;
  }

  // Decode accounting. Full acceptance: 1 + nextn tokens per request per step. The plots use tau = 1 + nextn * a,
  // where a is the share of drafts that get accepted.
  const fullTau = nextn => 1 + nextn;
  function tau(nextn, a) {
    if (!(a >= 0 && a <= 1)) throw new Error('接受率必须在 0 到 1 之间');
    return 1 + nextn * a;
  }

  const api = { timeline, compare, cumulative, expectedTokens, graphSize, stepTime, ranked, distribute, varlen, fixed, presetConfidences, fullTau, tau };
  root.VizMath = root.VizMath || {};
  root.VizMath.diSpecSched = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepInfer wide-ep widgets. Teaching model, not DeepInfer code.
   Rounding of redundant experts: deepinfer/model_executor/eplb/__init__.py resolve_num_extra_experts (pin a679bb86).
   Replication and placement: a single-layer port of deepinfer/model_executor/eplb/policy.py. */
(function (root) {
  'use strict';
  // 384 routed experts: legend of doc/images/wide_ep_decode_pareto.png ("384+64 experts").
  // The model config itself lives on Hugging Face, not in the repository, so this is an upstream report.
  const LOGICAL = 384;
  const EP_WIDTHS = [8, 16, 32, 64, 128];
  // examples/README.md: default decode batch of 64 requests x (1 + nextn 5) = 384 tokens per step.
  const DEFAULT_TOKENS = 384;
  const MODES = ['perCard', 'fixed32'];

  const isInt = (x) => Number.isInteger(x);

  // Python: padding = -(routed + min) % ep, then min + padding. Python's % never returns a negative number.
  function resolveExtra(numRouted, minExtra, ep) {
    if (!isInt(numRouted) || !isInt(minExtra) || !isInt(ep) || numRouted < 1 || minExtra < 0 || ep < 1) throw new Error('专家数、冗余下限和 EP 必须是非负整数，EP 至少为 1');
    const padding = ((-(numRouted + minExtra)) % ep + ep) % ep;
    return minExtra + padding;
  }

  // perCard: at least one redundant expert per card (the Q&A decode setting).
  // fixed32: at least 32 redundant experts in total (examples/_config.py default).
  function layout(ep, mode = 'perCard', logical = LOGICAL) {
    if (!MODES.includes(mode)) throw new Error('未知的冗余模式：' + mode);
    const minExtra = mode === 'perCard' ? ep : 32;
    const extra = resolveExtra(logical, minExtra, ep);
    const physical = logical + extra;
    return { ep, minExtra, extra, physical, local: physical / ep };
  }

  // Per card, per MoE layer, per decode step. tokens = tokens this card brings to the step (T).
  // weightVsEp8: expert weight bytes read, relative to EP8 (all local experts are hit in a big batch).
  // tokensPerCopyPerK: average tokens one expert copy serves, as a multiple of top-k (T * k / local).
  // dispatchPerK: hidden vectors this card sends out, as a multiple of k (T * k * (EP - 1) / EP, uniform targets).
  function stepTraffic(ep, tokens = DEFAULT_TOKENS, mode = 'perCard') {
    if (!(tokens > 0)) throw new Error('每卡 token 数必须大于零');
    const l = layout(ep, mode), base = layout(8, mode);
    return { ...l, tokens, weightVsEp8: l.local / base.local, tokensPerCopyPerK: tokens / l.local, dispatchPerK: tokens * (ep - 1) / ep };
  }

  /* ---------- EPLB toy: one MoE layer, 16 experts on 4 cards ---------- */
  const TOY = { experts: 16, cards: 4, extra: 4, capacity: 5, steps: 4, base: 30 };

  // Small deterministic generator (LCG), so a seed always gives the same loads.
  function rng(seed) {
    let s = (seed >>> 0) || 1;
    return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
  }

  // tokens[step][expert]: a few hot experts get 6x, 4x and 2.5x the base load, each value with +-30% noise.
  function toyLoads({ seed = 1, randomHot = false, hot } = {}) {
    const r = rng(seed);
    let h = hot ? [...hot] : [5, 6, 7];
    if (!hot && randomHot) {
      h = [];
      while (h.length < 3) { const e = Math.floor(r() * TOY.experts); if (!h.includes(e)) h.push(e); }
    }
    const boost = [6, 4, 2.5];
    const w = Array.from({ length: TOY.experts }, (_, j) => (h.includes(j) ? boost[h.indexOf(j)] : 1));
    const tokens = Array.from({ length: TOY.steps }, () => w.map(x => Math.round(TOY.base * x * (0.7 + 0.6 * r()))));
    return { tokens, hot: h };
  }

  // get_initial_global_physical_to_logical_map: [0 .. n-1, then extra copies of 0, 1, 2 ...].
  function initialMap(logical, extra) {
    return [...Array(logical).keys(), ...Array.from({ length: extra }, (_, i) => i % logical)];
  }

  const countsOf = (phys, logical) => { const c = Array(logical).fill(0); phys.forEach(e => c[e]++); return c; };
  const argmin = (a) => a.reduce((b, x, i) => (x < a[b] ? i : b), 0);

  // rebalance_experts_global, step 1: each round gives one copy to the expert whose extra copy
  // lowers the sum over steps of the largest per-copy load the most.
  function replicate(tokens, numPhysical) {
    const E = tokens[0].length, R = numPhysical - E;
    if (R < 0) throw new Error('物理槽位不能少于逻辑专家数');
    const count = Array(E).fill(1), phys = [...Array(E).keys()];
    for (let i = 0; i < R; i++) {
      const totals = Array(E).fill(0);
      for (const row of tokens) {
        const score = row.map((t, j) => (t + j * 1e-4) / count[j]);
        const m = score.reduce((b, x, j) => (x > score[b] ? j : b), 0);
        const replaced = row[m] / (count[m] + 1);
        const newMax = Math.max(...score.map((x, j) => (j === m ? replaced : x)));
        for (let j = 0; j < E; j++) totals[j] += j === m ? newMax : score[m];
      }
      const pick = argmin(totals);
      phys.push(pick);
      count[pick]++;
    }
    return { phys, count };
  }

  // _batch_greedy_indices: copies in falling load order; each goes to the non-full card that keeps
  // the sum over steps of the busiest card smallest. Ties go to the lower card id.
  function place(tokens, phys, count, capacity) {
    const P = phys.length, S = tokens.length;
    if (P % capacity) throw new Error('槽位数必须是每卡容量的整数倍');
    const cards = P / capacity;
    const vec = e => tokens.map(row => row[e] / count[e]);
    const weight = e => tokens.reduce((a, row) => a + row[e], 0) / count[e];
    const order = [...Array(P).keys()].sort((a, b) => weight(phys[b]) - weight(phys[a]));
    const loads = Array.from({ length: cards }, () => Array(S).fill(0)), peaks = Array(S).fill(0), occ = Array(cards).fill(0);
    const out = Array(P);
    for (const p of order) {
      const v = vec(phys[p]);
      let best = -1, bestScore = Infinity;
      for (let c = 0; c < cards; c++) {
        if (occ[c] === capacity) continue;
        const sc = v.reduce((a, x, s) => a + Math.max(loads[c][s] + x, peaks[s]), 0);
        if (sc < bestScore) { bestScore = sc; best = c; }
      }
      out[best * capacity + occ[best]] = phys[p];
      occ[best]++;
      v.forEach((x, s) => { loads[best][s] += x; peaks[s] = Math.max(peaks[s], loads[best][s]); });
    }
    return out;
  }

  function rebalance(tokens, numPhysical, capacity) {
    const r = replicate(tokens, numPhysical);
    return { phys: place(tokens, r.phys, r.count, capacity), count: r.count };
  }

  // loads[step][card]; an expert's tokens split evenly over its copies (the policy assumes this too).
  function cardLoads(tokens, phys, capacity) {
    const count = countsOf(phys, tokens[0].length), cards = phys.length / capacity;
    return tokens.map(row => Array.from({ length: cards }, (_, c) =>
      phys.slice(c * capacity, (c + 1) * capacity).reduce((a, e) => a + row[e] / count[e], 0)));
  }

  // stats_logger._moe_lb_ratio: sum of the busiest card over sum of the mean card.
  function moeLb(loads) {
    if (!loads.length) throw new Error('没有负载数据');
    let max = 0, mean = 0;
    for (const row of loads) { max += Math.max(...row); mean += row.reduce((a, b) => a + b, 0) / row.length; }
    return max / mean;
  }

  const api = { LOGICAL, EP_WIDTHS, DEFAULT_TOKENS, TOY, resolveExtra, layout, stepTraffic, rng, toyLoads, initialMap, replicate, place, rebalance, cardLoads, moeLb };
  root.VizMath = root.VizMath || {};
  root.VizMath.diWideEp = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepSeek page "attention" widget (rows one decode query reads, and the state a token keeps).
   Teaching model of strata-dsv41, not engine code. Page section numbers refer to content/columns/deepseek/attention.html.
   Upstream paths are in Niko1221/Strata at the pinned commit c62d5e3a15b40ea51c96aae9e8d36928965f53ab. */
(function (root) {
  'use strict';

  // Sec 3.1: the recipe reads a 128-row window ring, up to 512 picked compressed rows and a per-head sink. 64 heads share them.
  // src/dsv41/ds4_model.cu:8-10, src/dsv41/ds4_model.hpp:6-10, tools/dsv41_lab/ds4_lab.cu:1-4.
  const WINDOW = 128;
  const TOPK = 512;
  const HEADS = 64;
  // Sec 3.2: DeepSeek-V4.1-Flash has 40 layers. docs/DEEPSEEK41.md:3.
  const LAYERS = 40;
  // Sec 3.2: one ring row is 512 FP8 codes + 512 / 32 = 16 scales = 528 B.
  // src/dsv41/ds4_kernels.cuh:22-33, src/dsv41/ds4_model.cu:3209-3213.
  const RING_ROW_BYTES = 512 + 512 / 32;
  // Sec 3.3: one compressed row is 256 FP4 bytes + 512 / 16 = 32 E4M3 scales = 288 B.
  // src/dsv41/ds4_model.cu:10223-10232, src/dsv41/ds4_kernels.cuh:22-33.
  const COMP_ROW_BYTES = 256 + 512 / 16;
  // Sec 3.3: one index key is 128 dims of FP4 = 64 B + 4 B scale, padded to a multiple of 16 = 80 B.
  // src/dsv41/ds4_kernels.cuh:29-33, src/dsv41/ds4_model.cu:3211-3213.
  const INDEX_KEY_BYTES = 80;
  // Sec 3.4: the indexer kernel supports at most 32 heads; the lab comment says exactly 32 (teaching estimate: 32 heads x 128 dims per row).
  // src/dsv41/ds4_kernels.cu:2356-2362, tools/dsv41_lab/ds4_lab.cu:1-4.
  const INDEX_HEADS = 32;
  const INDEX_DIM = 128;
  // Sec 3.5: a source layer keeps one compressed row and one index key per row: 288 + 80 = 368 B.
  const SOURCE_ROW_BYTES = COMP_ROW_BYTES + INDEX_KEY_BYTES;
  // Sec 3.5: --context accepts 8K to 1M (setup.py:8533-8536); the default is 8,192 (docs/DEEPSEEK41.md:93).
  const MIN_CONTEXT = 1;
  const MAX_CONTEXT = 1048576;
  const DEFAULTS = { ctx: 8192, R: 1 };
  // Sec 3.4 and 3.6: reads per layer per step are capped at 128 + 512 rows.
  const MAX_ROWS_PER_LAYER = WINDOW + TOPK;

  function checkCtx(L) {
    if (!Number.isInteger(L) || L < MIN_CONTEXT || L > MAX_CONTEXT) throw new Error('上下文长度必须是 1 到 1,048,576 的整数');
  }
  // R = 0: no compressed rows (window-only layer). src/dsv41/ds4_model.cu:531.
  function checkR(R) {
    if (!Number.isInteger(R) || R < 0) throw new Error('压缩比 R 必须是非负整数');
  }

  const ringBytesPerLayer = () => WINDOW * RING_ROW_BYTES;   // 128 x 528 = 67,584
  const ringBytesTotal = () => LAYERS * ringBytesPerLayer(); // 2,703,360 = 2.58 MiB
  const stepBytesPerLayer = () => WINDOW * RING_ROW_BYTES + TOPK * COMP_ROW_BYTES;   // 215,040 (sec 3.6)

  // n = floor(position / R): compressed rows that exist now (sec 3.4; ds4_model.cu:10151-10155).
  function compressedRows(L, R) {
    checkCtx(L); checkR(R);
    return R === 0 ? 0 : Math.floor(L / R);
  }
  // A token at position p sees p + 1 ring rows, at most 128 (sec 3.2; ds4_model.cu:10090-10118).
  function windowRows(L) { checkCtx(L); return Math.min(WINDOW, L); }
  // The indexer picks min(512, n); all rows when n <= 512 (sec 3.4; ds4_model.cu:10151-10155).
  function pickedRows(n) {
    if (!Number.isInteger(n) || n < 0) throw new Error('行数必须是非负整数');
    return Math.min(TOPK, n);
  }

  // What the last token of a context of length L reads in one layer with compression ratio R.
  function readState(L, R) {
    const n = compressedRows(L, R), window = windowRows(L), picked = pickedRows(n);
    return { L, R, n, window, picked, total: window + picked, bytes: window * RING_ROW_BYTES + picked * COMP_ROW_BYTES };
  }

  // Sec 3.4: scoring cost of one decode step on a layer that scores every row (no candidate-block prefilter).
  function indexerScan(L, R) {
    const rows = compressedRows(L, R);
    return { rows, keyBytes: rows * INDEX_KEY_BYTES, macs: rows * INDEX_HEADS * INDEX_DIM };
  }

  // Sec 3.4: scoring pairs while reading a prompt of L tokens: sum over p = 1..L of floor(p / R). L(L + 1) / 2 for R = 1.
  function promptPairs(L, R) {
    checkCtx(L); checkR(R);
    if (R === 0) return 0;
    const q = Math.floor(L / R), r = L - q * R;
    return R * q * (q - 1) / 2 + q * (r + 1);
  }

  // Sec 3.5: the state kept for one context. Ring: 40 layers, fixed. One source layer: ceil(L / R) + 1 rows x 368 B
  // (ds4_model.cu:2401). Naive: every layer keeps one FP8 row per position.
  function keptState(L, R) {
    checkCtx(L); checkR(R);
    const sourceRows = R === 0 ? 0 : Math.ceil(L / R) + 1;
    return { ringBytes: ringBytesTotal(), sourceRows, sourceBytes: sourceRows * SOURCE_ROW_BYTES, naiveBytes: LAYERS * RING_ROW_BYTES * L };
  }

  // Deterministic sample of k distinct row positions in [0, n), sorted. Only for drawing: real picks follow the scores.
  function pickPositions(n, k) {
    if (!Number.isInteger(n) || n < 0 || !Number.isInteger(k) || k < 0 || k > n) throw new Error('挑选数必须在 0 到 n 之间');
    if (k === n) return Array.from({ length: n }, (_, i) => i);
    const seen = new Set();
    let s = 2463534242;   // xorshift32 seed
    while (seen.size < k) {
      s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0;
      seen.add(s % n);
    }
    return [...seen].sort((a, b) => a - b);
  }

  const api = {
    WINDOW, TOPK, HEADS, LAYERS, RING_ROW_BYTES, COMP_ROW_BYTES, INDEX_KEY_BYTES, INDEX_HEADS, INDEX_DIM, SOURCE_ROW_BYTES,
    MIN_CONTEXT, MAX_CONTEXT, MAX_ROWS_PER_LAYER, DEFAULTS,
    ringBytesPerLayer, ringBytesTotal, stepBytesPerLayer, compressedRows, windowRows, pickedRows, readState, indexerScan,
    promptPairs, keptState, pickPositions,
  };
  root.VizMath = root.VizMath || {};
  root.VizMath.dsAttentionState = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepSeek column widget ds-draft-window (page 5.2, figure DS5-2). Teaching model.
   Upstream = https://github.com/Niko1221/Strata at the locked commit c62d5e3a15b40ea51c96aae9e8d36928965f53ab.
   - keptDrafts(): the gate loop of ds4_main.cpp. Count drafts from the first; stop at the first one whose confidence is
     below the floor or whose running product is below the cumulative gate; the rest are dropped.
   - expectedWords(): E = 1 + c1 + c1c2 + ... + c1..ck over the k kept drafts (page 5.2 "来试一试"; derivation in chapter 19.2).
     Treating the confidence as a conditional acceptance rate is the page's teaching assumption, not an engine fact. */
(function (root) {
  'use strict';

  // Block size of the DSpark pack: one block forward gives 5 drafts and 5 confidences.
  // Source: page 5.1; src/dsv41/ds4_model.cu:533-536 (geometry read from the pack), ds4_model.cu:2350 (--dspark-block cap).
  const BLOCK = 5;
  // Teaching confidences of the static figure DS5-2 (not measured). Source: page 5.2, figure DS5-2.
  const PRESET_CONF = [0.80, 0.62, 0.45, 0.35, 0.28];
  // Per-draft floor, default dspark_conf 0.5. Source: page 5.2 "第一道门槛"; src/dsv41/ds4_model.hpp:52-55, ds4_main.cpp:281-286.
  const FLOOR = 0.5;
  // Cumulative gate shown on the figure. The engine default is 0 (off) except on RDNA4 (0.5).
  // Source: page 5.2 "连乘门槛的默认值跟着硬件走"; ds4_experts_rule.hpp:197-201; ds4_main.cpp:169-175.
  const CUM = 0.5;
  // Hard cap on drafts per round: min(block size, --dspark-depth). The engine default depth 64 never binds; 5 is the block size.
  // Source: page 5.2; ds4_main.cpp:238-244 (loop caps), ds4_main.cpp:165 (--dspark-depth default).
  const DEPTH = BLOCK;
  // Highest confidence the widget will scale to; sigmoid output never reaches 1. Teaching choice, no upstream source.
  const MAX_CONF = 0.99;
  const DEFAULTS = Object.freeze({ floor: FLOOR, cum: CUM, depth: DEPTH, scale: 1 });
  // Tolerance so a product exactly on the gate passes (the engine stops only when strictly below).
  const EPS = 1e-9;

  const unit = (x, name) => { if (!(x >= 0 && x <= 1)) throw new Error(name + ' 必须在 0 到 1 之间'); };

  // Running product of the confidences: draft j is useful only if drafts 1..j-1 were all accepted.
  function cumulative(conf) {
    let acc = 1;
    return conf.map(p => { unit(p, '置信度'); acc *= p; return acc; });
  }

  // Number of drafts that enter the verify window.
  function keptDrafts(conf, { floor = 0, cum = 0, depth = BLOCK } = {}) {
    unit(floor, '下限'); unit(cum, '连乘门槛');
    if (!Number.isInteger(depth) || depth < 0) throw new Error('草稿数必须是非负整数');
    const cap = Math.min(depth, BLOCK, conf.length), run = cumulative(conf);
    let k = 0;
    while (k < cap && conf[k] >= floor - EPS && run[k] >= cum - EPS) k++;
    return k;
  }

  // Expected words out of one verify round that checks the first k drafts.
  function expectedWords(conf, k) {
    if (!Number.isInteger(k) || k < 0 || k > conf.length) throw new Error('k 超出草稿个数');
    return 1 + cumulative(conf).slice(0, k).reduce((a, b) => a + b, 0);
  }

  // Window rows: the last committed word y plus k drafts. Source: page 5.3; ds4_model.cu:7952-7958.
  function windowRows(k) {
    if (!Number.isInteger(k) || k < 0 || k > BLOCK) throw new Error('草稿数必须在 0 到 ' + BLOCK + ' 之间');
    return k + 1;
  }

  // The acceptance knob: multiply every confidence by scale, clamp to [0, MAX_CONF]. Scale 1 keeps the preset.
  function scaleConf(conf, scale) {
    if (!(scale >= 0) || !Number.isFinite(scale)) throw new Error('缩放必须是非负数');
    return conf.map(p => { unit(p, '置信度'); return Math.min(MAX_CONF, p * scale); });
  }

  // The three rows of the figure: no gate, floor only, floor plus cumulative gate. Depth applies to all three.
  function threeCuts(conf, { floor, cum, depth }) {
    const row = g => { const k = keptDrafts(conf, { ...g, depth }); return { k, rows: windowRows(k), words: expectedWords(conf, k) }; };
    return { none: row({ floor: 0, cum: 0 }), floor: row({ floor, cum: 0 }), both: row({ floor, cum }) };
  }

  const api = { BLOCK, PRESET_CONF, DEFAULTS, MAX_CONF, cumulative, keptDrafts, expectedWords, windowRows, scaleConf, threeCuts };
  root.VizMath = root.VizMath || {};
  root.VizMath.dsDraftWindow = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepSeek column widget ds-engram-read (page: content/columns/deepseek/engram.html, section 4.5).
   Teaching model: words per second <= SSD read speed / MB read from the disk per word. It is an upper bound;
   the experts also need CPU time. 1 GB is 1000 MB, as on the page (3.6 GB/s / 48 MB = 75 words/s).
   Upstream = https://github.com/Niko1221/Strata at c62d5e3a15b40ea51c96aae9e8d36928965f53ab. */
(function (root) {
  'use strict';

  const MB_PER_GB = 1000; // page 4.5: 3.6 GB/s ÷ 48 MB → 75 and ÷ 111 MB → 32, so decimal units.

  // Measured Mac points. mb: "Read from the SSD per word", docs/DEEPSEEK_MAC.md:50 (M5 Max 128 GB, 2.00 bpw 48 MB, 2.25 bpw 111 MB).
  // tps: mid-points of the ranges in the short-answer code hint, as used in figure DS4-5 on the page
  // (2.00 套装 15.2–16.0 → 15.6; 2.25 套装 14.7–15.3 → 15.0). Teaching mid-points, not upstream numbers.
  const MEASURED = [
    { id: 'q2', mb: 48, tps: 15.6 },
    { id: 'q225', mb: 111, tps: 15.0 },
  ];

  // Default SSD read speed: the 3.6 GB/s NVMe drive of the RTX 5070 machine, docs/DEEPSEEK41.md:63-64.
  // Default MB per word: the 2.00 bpw pack, docs/DEEPSEEK_MAC.md:50.
  const DEFAULTS = { gbps: 3.6, mb: 48 };

  // Slider ranges. Chosen for teaching: 0.1 to 4 GB/s is the span of the chart axis and holds the 3.6 GB/s drive;
  // 10 to 200 MB per word covers both packs (48 and 111 MB).
  const RANGES = { gbps: { min: 0.1, max: 4, step: 0.1 }, mb: { min: 10, max: 200, step: 1 } };

  // Chart axes of the static figure on the page: 0-4 GB/s across, 0-85 words/s up.
  const axes = { xMax: 4, yMax: 85 };
  // Pixel box of the static figure (viewBox 400 x 254): x from 48 to 380, zero line at y 212, top at y 64.1.
  const box = { x0: 48, x1: 380, y0: 212, y1: 64.1 };
  const geometry = {
    x: g => box.x0 + g / axes.xMax * (box.x1 - box.x0),
    y: w => box.y0 - w / axes.yMax * (box.y0 - box.y1),
  };

  const finite = (x, name) => { if (typeof x !== 'number' || !Number.isFinite(x)) throw new Error(name + ' 必须是有限的数'); };
  const pos = (x, name) => { finite(x, name); if (!(x > 0)) throw new Error(name + ' 必须大于零'); };
  const nonneg = (x, name) => { finite(x, name); if (x < 0) throw new Error(name + ' 不能为负'); };

  // Words per second at most, for a disk that reads gbps GB/s and a word that reads mb MB.
  function upperBound(gbps, mb) {
    nonneg(gbps, '读速'); pos(mb, '每字读盘量');
    return gbps * MB_PER_GB / mb;
  }

  // The read speed (GB/s) a word rate needs at least: the inverse of upperBound.
  function requiredRead(tps, mb) {
    nonneg(tps, '字速'); pos(mb, '每字读盘量');
    return tps * mb / MB_PER_GB;
  }

  // How many times the measured speed fits under the bound (below 1 means the disk alone caps it lower).
  function headroom(gbps, mb, tps) {
    pos(tps, '字速');
    return upperBound(gbps, mb) / tps;
  }

  const clamp = (x, lo, hi) => { finite(x, '值'); return Math.min(hi, Math.max(lo, x)); };

  // Two end points of the line words = speed x 1000 / mb, cut at the top of the chart.
  function curve(mb) {
    pos(mb, '每字读盘量');
    const top = upperBound(axes.xMax, mb);
    if (top <= axes.yMax) return [{ gbps: 0, wps: 0 }, { gbps: axes.xMax, wps: top }];
    return [{ gbps: 0, wps: 0 }, { gbps: requiredRead(axes.yMax, mb), wps: axes.yMax }];
  }

  // The state the static figure shows.
  function defaultState() {
    return {
      gbps: DEFAULTS.gbps,
      limits: MEASURED.map(p => upperBound(DEFAULTS.gbps, p.mb)),
      required: MEASURED.map(p => requiredRead(p.tps, p.mb)),
    };
  }

  const api = { MB_PER_GB, MEASURED, DEFAULTS, RANGES, axes, geometry, upperBound, requiredRead, headroom, clamp, curve, defaultState };
  root.VizMath = root.VizMath || {};
  root.VizMath.dsEngramRead = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepSeek column widget ds-experts-faster (page deepseek/experts, section 2.5).
   Teaching model, not engine code. Upstream pin: c62d5e3a15b40ea51c96aae9e8d36928965f53ab.
   Assumption of the model: every expert is equally likely to be picked, so the chance that a picked
   expert sits in graphics memory equals the share of experts that sit there. The real engine fills
   hottest-first from the profile (page 2.2, 2.3), which does better than this. */
(function (root) {
  'use strict';
  // 40 layers x 384 experts = 15,360 experts. Page 2.1; DEEPSEEK41.md:3-4 and :15 ("15,360 of 18.8 MB").
  const LAYERS = 40;
  const PER_LAYER = 384;
  const TOTAL_EXPERTS = LAYERS * PER_LAYER;
  // Bytes of one expert, in MB. q8: UD-Q8_K_XL, 18.8 MB (page 2.1; DEEPSEEK41.md:15).
  // bit2: the 2-bit set, about 8.6 MB (page 2.1: 132 GB / 15,360; DEEPSEEK41.md:51-55 gives 109 + 23 = 132 GB).
  const EXPERT_MB = { q8: 18.8, bit2: 8.6 };
  const SETS = Object.keys(EXPERT_MB);
  // Experts per word: the model routes top-6 (Full, page 2.1 and 2.5; DEEPSEEK41.md:3-4);
  // Faster keeps the router's top 5 and renormalises (page 2.5; src/dsv41/ds4_experts_rule.hpp:3-6; DEEPSEEK41.md:130).
  const FULL_K = 6;
  const FASTER_K = 5;
  // Per-card reserve: 600 MiB. Page 2.2 rule (1); src/dsv41/ds4_model.hpp:29-31 and src/dsv41/ds4_model.cu:4616-4617.
  // The extra integrated-GPU reserve (Windows only) and the one spare slot per mixed layer
  // (ds4_model.cu:4688-4703) are left out of this model.
  const RESERVE_MIB = 600;
  // --vram-experts default 1.0 (ds4_model.hpp:29-31; page 2.2 rule (1)).
  const VRAM_EXPERTS = 1.0;
  const MIB = 1048576; // bytes in one MiB
  // Widget range: one card with this much free memory (GiB) holds the whole 18.8 MB set (needs about 269.5 GiB).
  const MAX_FREE_GIB = 280;
  // Default state = the static figure DS2-4 (page 2.5): "6 个都不常驻", nothing in graphics memory, Q8 set.
  const DEFAULT_FREE_GIB = 0;
  const DEFAULT_SET = 'q8';

  const finite = (x) => typeof x === 'number' && Number.isFinite(x);
  function checkSet(set) {
    if (!SETS.includes(set)) throw new Error('未知的文件集：' + set);
    return EXPERT_MB[set];
  }

  // Budget for experts on one card, in MB: (free - 600 MiB reserve) x vramExperts, never below zero.
  function vramBudgetMB(freeGiB, vramExperts = VRAM_EXPERTS) {
    if (!finite(freeGiB) || freeGiB < 0) throw new Error('空闲显存必须是不小于零的有限数');
    if (!finite(vramExperts) || vramExperts < 0 || vramExperts > 1) throw new Error('--vram-experts 必须在 0 到 1 之间');
    return Math.max(0, freeGiB * 1024 - RESERVE_MIB) * MIB / 1e6 * vramExperts;
  }

  // Whole experts only; a partial expert does not count.
  function residentExperts(freeGiB, set = DEFAULT_SET) {
    const size = checkSet(set);
    return Math.min(TOTAL_EXPERTS, Math.floor(vramBudgetMB(freeGiB) / size));
  }
  const residentShare = (freeGiB, set = DEFAULT_SET) => residentExperts(freeGiB, set) / TOTAL_EXPERTS;
  const totalGB = (set = DEFAULT_SET) => TOTAL_EXPERTS * checkSet(set) / 1000;

  // One word, k experts picked: total expert bytes, and the part that is not in graphics memory.
  function wordBill(k, freeGiB, set = DEFAULT_SET) {
    if (!Number.isInteger(k) || k < 1 || k > PER_LAYER) throw new Error('每字专家数必须是 1 到 384 的整数');
    const size = checkSet(set);
    const share = residentShare(freeGiB, set);
    const totalMB = k * size;
    const offShare = 1 - share;
    const offMB = totalMB * offShare;
    return { k, sizeMB: size, totalMB, residentShare: share, offShare, offMB, residentMB: totalMB - offMB };
  }

  // Full against Faster. savedPct is -1/6 whenever something is read from RAM or SSD, else 0.
  function compare(freeGiB, set = DEFAULT_SET) {
    const full = wordBill(FULL_K, freeGiB, set), faster = wordBill(FASTER_K, freeGiB, set);
    const savedMB = full.offMB - faster.offMB;
    return { full, faster, savedMB, savedPct: full.offMB > 0 ? faster.offMB / full.offMB - 1 : 0 };
  }

  const api = { LAYERS, PER_LAYER, TOTAL_EXPERTS, EXPERT_MB, SETS, FULL_K, FASTER_K, RESERVE_MIB, VRAM_EXPERTS, MAX_FREE_GIB, DEFAULT_FREE_GIB, DEFAULT_SET, vramBudgetMB, residentExperts, residentShare, totalGB, wordBill, compare };
  root.VizMath = root.VizMath || {};
  root.VizMath.dsExpertsFaster = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);

/* Pure numbers behind the DeepSeek overview widget "where the files go". Teaching model, not Strata code.
   Page: content/columns/deepseek/overview.html, sections 1.2 (file sets) and 1.3 (three-tier placement).
   Upstream: Niko1221/Strata pinned at c62d5e3a15b40ea51c96aae9e8d36928965f53ab.
   Two placements are measured and copied as measured (PRESETS). Everything else uses the estimate rule below. */
(function (root) {
  'use strict';
  const GB = 1e9;
  // One GiB in decimal GB. Card sizes are catalogue figures in GiB (32 for an R9700): strata_control/dsv41_fit.py:30 and :213-216 (_cap_gb).
  const GIB_GB = 1073741824 / GB;
  // Page 1.3 "三层放置": "共 128 GB 显存" means 4 x 32 GiB cards. Cards are assumed to hold at most 32 GB each (R9700), to count the reserve.
  const CARD_GB = 32;
  // Page 1.3: the engine leaves about 1.15 GB free on each card (600 MiB reserve + ~0.5 GB buffers). strata_control/dsv41_fit.py:44.
  const RESERVE_PER_CARD_GB = 1.15;
  // Page 1.3: "CPU 侧要有大约同样多的空闲内存才能留在缓存里"; the engine and the system keep 9 GB of RAM beside the experts. dsv41_fit.py:46.
  const REST_RAM_GB = 9.0;
  // Below this much RAM beyond the CPU experts, "fits" turns into "tight". dsv41_fit.py:47 (used at :478).
  const SPARE_FITS_GB = 4.0;
  // Page 1.3 (Strix Halo): 12 GB kept for Windows and the desktop out of the one memory pool. dsv41_fit.py:95 (used at :352).
  const UMA_RESERVE_GB = 12.0;
  // Page 1.2: 40 layers x 384 experts = 15,360 experts. dsv41_fit.py:34-36.
  const EXPERTS_TOTAL = 40 * 384;

  // File sets. Sizes in GB (bytes / 1e9).
  // ud: UD-Q8_K_XL, page 1.2. 508,376,763,197 B in nine shards (dsv41_fit.py:31); experts 288,777,830,400 B (:33);
  //   Engram 202,758,032,592 B (:32); dense weights = rest = 16.84 GB (:40, page "16.8 GB").
  // IST-DAS sets, page 1.2: set bytes and expert GB from dsv41_fit.py:65 (2.00), :70 (1.75), :74 (2.25). Dense weights = set - experts = 6.16 GB
  //   (ISTA_DENSE_GB, :88). Engram 110,595,290,816 B (:60, page "111 GB", shared by all three), drafter 7,976,914,240 B (:61, page "8 GB").
  const ISTA = { engramGb: 110595290816 / GB, drafterGb: 7976914240 / GB };
  const mk = (id, label, bpw, setBytes, expertsGb, extra) => {
    const setGb = setBytes / GB;
    return { id, label, bpw, setGb, expertsGb, denseGb: setGb - expertsGb, ...extra };
  };
  const SETS = {
    ud: mk('ud', 'UD-Q8_K_XL', null, 508376763197, 288777830400 / GB, { engramGb: 202758032592 / GB, drafterGb: 0 }),
    ist175: mk('ist175', 'IST-DAS 1.75', 1.75, 120721120256, 114.56, ISTA),
    ist200: mk('ist200', 'IST-DAS 2.00', 2.0, 138238893056, 132.07, ISTA),
    ist225: mk('ist225', 'IST-DAS 2.25', 2.25, 155225824256, 149.06, ISTA),
  };
  // UD: the nine shards already contain the Engram, so dense + experts + Engram is the whole 508.4 GB.
  SETS.ud.denseGb = SETS.ud.setGb - SETS.ud.expertsGb - SETS.ud.engramGb;
  const SET_IDS = ['ud', 'ist175', 'ist200', 'ist225'];

  function set(id) {
    if (!Object.prototype.hasOwnProperty.call(SETS, id)) throw new Error('未知的文件集：' + id);
    return SETS[id];
  }
  // Total disk of a set. UD: 508.4 GB. IST-DAS: model + Engram + drafter = 239 / 257 / 274 GB (page 1.2; DEEPSEEK41.md:29-31).
  function diskGb(id) {
    const s = set(id);
    return s.id === 'ud' ? s.setGb : s.setGb + s.engramGb + s.drafterGb;
  }

  // Measured placements, copied from the page (page 1.3).
  // r9700: 4 x R9700 (32 GB each) + 251 GB RAM, UD set: 6,197 experts (116.5 GB) in graphics memory, 9,163 (172.3 GB) on the CPU.
  //   Source: DEEPSEEK41.md:19-20; also dsv41_fit.py:14-16.
  // strix: Ryzen AI Max, 128 GB pool (64 GB BIOS carve-out + 64 GB seen by Windows), 2.00 set: about 109 GB of experts in the pool, 23 GB read from SSD.
  //   Source: DEEPSEEK41.md:51-53.
  const PRESETS = {
    r9700: { state: { setId: 'ud', unified: false, vram: 128, ram: 251 }, expertsVram: 116.5, expertsVramCount: 6197, expertsCpuCount: 9163 },
    strix: { state: { setId: 'ist200', unified: true, vram: 128, ram: 0 }, expertsVram: 109 },
  };
  const DEFAULT = { ...PRESETS.r9700.state };

  function check(s) {
    if (!s || typeof s !== 'object') throw new Error('缺少输入');
    set(s.setId);
    for (const k of s.unified ? ['vram'] : ['vram', 'ram']) {
      if (typeof s[k] !== 'number' || !Number.isFinite(s[k]) || s[k] < 0) throw new Error(`${k} 必须是不小于零的有限数字`);
    }
  }

  // Cards of at most CARD_GB each.
  const cardsFor = (vram) => (vram > 0 ? Math.ceil(vram / CARD_GB) : 0);
  const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));

  function finish(s, st, kind, p) {
    const perExpert = st.expertsGb / EXPERTS_TOTAL;
    const expertsVramCount = p.expertsVramCount ?? Math.round(p.expertsVram / perExpert);
    const expertsRamCount = p.expertsRamCount ?? Math.round(p.expertsRam / perExpert);
    const out = {
      setId: s.setId, unified: !!s.unified, kind,
      denseVram: p.denseVram, expertsVram: p.expertsVram, expertsRam: p.expertsRam, expertsSsd: p.expertsSsd,
      engramGb: st.engramGb, engramWhere: p.engramWhere, drafterGb: st.drafterGb,
      expertsVramCount, expertsRamCount, expertsSsdCount: EXPERTS_TOTAL - expertsVramCount - expertsRamCount,
      vramCapGb: p.vramCapGb, ramGb: s.unified ? 0 : s.ram, ramNeededGb: p.ramNeededGb, spareRamGb: p.spareRamGb,
      cards: s.unified ? 0 : cardsFor(s.vram), verdict: p.verdict,
    };
    out.tiers = {
      vram: out.denseVram + out.expertsVram,
      ram: out.expertsRam + (out.engramWhere === 'ram' ? out.engramGb : 0),
      ssd: out.expertsSsd + (out.engramWhere === 'ssd' ? out.engramGb : 0) + out.drafterGb,
    };
    return out;
  }

  // The estimate rule (teaching estimate, simpler than strata_control/dsv41_fit.py plan() at :408):
  //  1. dense weights go to graphics memory first (page 1.3);
  //  2. experts fill the rest of graphics memory (cards in GiB, 1.15 GB reserved per card);
  //  3. the experts left are computed on the CPU and stay cached in RAM, which keeps 9 GB for the engine and the system;
  //  4. what RAM cannot cache is read from the SSD (page 1.3: "内存更少，这部分专家改读 SSD，速度变慢");
  //  5. a 2-bit set's Engram table goes to RAM only if RAM can hold all of it (page 1.3: "从内存或 SSD 读"); UD's table never does.
  // Unified memory (Strix Halo): one pool; dense weights and 12 GB for the system first, then experts, the rest from SSD (dsv41_fit.py:343-352).
  function estimate(s) {
    check(s);
    const st = set(s.setId);
    const E = st.expertsGb, D = st.denseGb;
    if (s.unified) {
      const room = s.vram - D - UMA_RESERVE_GB;
      const expertsVram = clamp(room, 0, E);
      return finish(s, st, 'estimate', {
        denseVram: D, expertsVram, expertsRam: 0, expertsSsd: E - expertsVram, engramWhere: 'ssd',
        vramCapGb: s.vram, ramNeededGb: 0, spareRamGb: 0,
        verdict: s.vram === 0 ? 'noCard' : room < 0 ? 'oom' : E - expertsVram > 0 ? 'spills' : 'fits',
      });
    }
    const n = cardsFor(s.vram);
    const cap = s.vram * GIB_GB, room = cap - n * RESERVE_PER_CARD_GB - D;
    const expertsVram = clamp(room, 0, E);
    const cpu = E - expertsVram;
    const expertsRam = Math.min(cpu, Math.max(0, s.ram - REST_RAM_GB));
    const spare = s.ram - (cpu + REST_RAM_GB);
    const engramWhere = st.id !== 'ud' && s.ram - REST_RAM_GB - expertsRam >= st.engramGb ? 'ram' : 'ssd';
    return finish(s, st, 'estimate', {
      denseVram: D, expertsVram, expertsRam, expertsSsd: cpu - expertsRam, engramWhere,
      vramCapGb: cap, ramNeededGb: cpu + REST_RAM_GB, spareRamGb: Math.max(0, spare),
      verdict: s.vram === 0 ? 'noCard' : room < 0 ? 'oom' : spare < 0 ? 'spills' : spare < SPARE_FITS_GB ? 'tight' : 'fits',
    });
  }

  // Measured placement for the two settings the page measured, the estimate for everything else.
  function place(s) {
    const e = estimate(s);
    const st = set(s.setId);
    for (const key of Object.keys(PRESETS)) {
      const pr = PRESETS[key], t = pr.state;
      if (s.setId !== t.setId || !!s.unified !== t.unified || s.vram !== t.vram || (!t.unified && s.ram !== t.ram)) continue;
      const E = st.expertsGb;
      const expertsVram = pr.expertsVram;
      if (t.unified) {
        return finish(s, st, 'measured', { ...e, expertsVram, expertsRam: 0, expertsSsd: E - expertsVram, expertsVramCount: undefined });
      }
      return finish(s, st, 'measured', { ...e, expertsVram, expertsRam: E - expertsVram, expertsSsd: 0, expertsVramCount: pr.expertsVramCount, expertsRamCount: pr.expertsCpuCount });
    }
    return e;
  }

  // Share of the files in each tier (for bar widths).
  function shares(p) {
    const t = p.tiers.vram + p.tiers.ram + p.tiers.ssd;
    return { vram: p.tiers.vram / t, ram: p.tiers.ram / t, ssd: p.tiers.ssd / t };
  }

  const api = {
    GIB_GB, CARD_GB, RESERVE_PER_CARD_GB, REST_RAM_GB, SPARE_FITS_GB, UMA_RESERVE_GB, EXPERTS_TOTAL,
    SETS, SET_IDS, PRESETS, DEFAULT, diskGb, cardsFor, estimate, place, shares,
  };
  root.VizMath = root.VizMath || {};
  root.VizMath.dsOverviewTiers = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
