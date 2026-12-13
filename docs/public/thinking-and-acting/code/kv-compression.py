# 第 1.10 章：推理时的 KV 缓存压缩——在 Qwen2.5-0.5B 上试量化、淘汰与跨层共享
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/kv-compression
#
# 依赖：torch、safetensors、tokenizers、huggingface_hub（与第 1.6 章的 attention-sink.py 相同）。
# 第一次运行会下载 Qwen/Qwen2.5-0.5B（约 1 GB；也可以从 ModelScope 下载 model.safetensors 和 tokenizer.json，
# 放进一个目录，再设环境变量 QWEN_DIR 指向它）。4 核 CPU 全部跑完约 6 分钟，结果缓存在 .cache/kv-compression.json，
# 可以用 --max-seconds 分几次跑。
#
# 场景：先把一段约 480 个 token 的“上下文”（10 首唐诗）整段预填充，得到完整的 KV 缓存；
# 然后按某种方法压缩缓存（量化，或者只留一部分 token），之后生成的 token 只能看压缩后的缓存。
# 量的是“回忆”：上下文里出现过的一首诗，在后面被再次提起时，模型能不能照着缓存把它接下去。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import json
import math
from pathlib import Path

import torch
from torch.nn import functional as F
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from tokenizers import Tokenizer

parser = argparse.ArgumentParser()
parser.add_argument("--export", type=Path, default=None)
parser.add_argument("--cache", type=Path, default=Path(".cache/kv-compression.json"))
parser.add_argument("--max-seconds", type=float, default=None, help="本次最多算这么多秒，没算完的下次接着算")
args = parser.parse_args()
torch.set_num_threads(4)

# region corpus
import hashlib
import json
import os
from pathlib import Path
from urllib.request import urlopen

CORPUS_URL = "https://lewislau86.github.io/tinyllm/data/tang-poems.jsonl"
CORPUS_SHA256 = "764f0614663c20e95927c6ecb63e454629f6cb0efefe9ac84454e256f7173fb1"

def load_poems(n):
    """本课统一唐诗语料的前 n 首（来源和处理方式见“实验环境”页）。
    依次找：环境变量 TINYLLM_DATA、当前目录、../data/（整包下载解压后的位置）；都没有就从网站下载一份。"""
    candidates = [os.environ.get("TINYLLM_DATA", ""), "tang-poems.jsonl", "../data/tang-poems.jsonl"]
    path = next((Path(p) for p in candidates if p and Path(p).exists()), None)
    if path is None:
        path = Path("tang-poems.jsonl")
        with urlopen(CORPUS_URL, timeout=120) as r:
            path.write_bytes(r.read())
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != CORPUS_SHA256:
        raise RuntimeError(f"{path} 不是本课使用的语料版本，删掉它再运行一次即可重新下载")
    return [json.loads(line) for line in raw.decode("utf-8").splitlines()[:n]]
# endregion corpus

# region model
# Qwen2.5-0.5B：24 层，宽 896；14 个 query 头、2 个 KV 头（GQA，每 7 个 query 头共用一组 K、V），每头 64 维；
# RoPE 的 base 是 100 万；Q、K、V 投影带偏置。这里照它的结构自己写前向，方便改动缓存。
REPO = "Qwen/Qwen2.5-0.5B"


def fetch(name):
    """优先用环境变量 QWEN_DIR 指向的本地目录（例如从 ModelScope 下载的文件），否则从 Hugging Face 下载。"""
    local = os.environ.get("QWEN_DIR")
    return os.path.join(local, name) if local else hf_hub_download(REPO, name)


W = {k: v.float() for k, v in load_file(fetch("model.safetensors")).items()}
tok = Tokenizer.from_file(fetch("tokenizer.json"))
L, H, HKV, HD, D = 24, 14, 2, 64, 896
G = H // HKV


def rms(x, w):
    return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + 1e-6) * w


def rotary(x, pos):
    inv = 1.0 / 1e6 ** (torch.arange(0, HD, 2).float() / HD)
    ang = pos.float()[:, None] * inv
    cos, sin = torch.cat([ang.cos()] * 2, -1), torch.cat([ang.sin()] * 2, -1)
    x1, x2 = x[..., :HD // 2], x[..., HD // 2:]
    return x * cos + torch.cat([-x2, x1], -1) * sin


@torch.no_grad()
def forward(ids, C, compress=None, select=None, share=None, probe=None):
    """前 C 个位置是上下文：它们之间的注意力照常计算（预填充是精确的）；C 之后的位置读的是“压缩后的缓存”：
      compress(l, k, v) → 量化后的 k、v（只作用于上下文部分，即缓存里存的东西）；k、v 形状为 (KV 头, C, 64)；
      select(l, a_ctx) → (KV 头, C) 布尔：每组 KV 在上下文里还留着哪些 token（淘汰）；a_ctx 是预填充的注意力，
                        已按 KV 组把 7 个 query 头加在一起，形状 (KV 头, C, C)；
      share：集合，里面的层不用自己的 K、V，而用上一层缓存的（跨层共享）。"""
    T = ids.shape[0]
    x = W["model.embed_tokens.weight"][ids]
    pos = torch.arange(T)
    causal = torch.tril(torch.ones(T, T, dtype=torch.bool))
    prev = None
    for l in range(L):
        p = f"model.layers.{l}."
        h = rms(x, W[p + "input_layernorm.weight"])
        proj = lambda n: h @ W[p + f"self_attn.{n}_proj.weight"].T + W[p + f"self_attn.{n}_proj.bias"]
        q = rotary(proj("q").view(T, H, HD).transpose(0, 1), pos)
        k = rotary(proj("k").view(T, HKV, HD).transpose(0, 1), pos)
        v = proj("v").view(T, HKV, HD).transpose(0, 1)
        kc, vc = k.clone(), v.clone()                                     # 后面的 token 看到的缓存
        if share is not None and l in share:
            kc[:, :C], vc[:, :C] = prev
        if compress is not None:
            kc[:, :C], vc[:, :C] = compress(l, kc[:, :C], vc[:, :C])
        prev = (k[:, :C], v[:, :C])
        if probe is not None:
            probe.append(prev)
        rep = lambda t: t.repeat_interleave(G, 0)                          # GQA：每组 K、V 给 7 个 query 头用
        s_pre = (q[:, :C] @ rep(k[:, :C]).transpose(-1, -2)) / math.sqrt(HD)
        a_pre = torch.softmax(s_pre.masked_fill(~causal[:C, :C], float("-inf")), -1)
        keep = causal[C:].expand(H, -1, -1).clone()                       # (H, T-C, T)
        if select is not None:
            kept = select(l, a_pre.view(HKV, G, C, C).sum(1))              # (KV 头, C)
            keep[:, :, :C] &= rep(kept)[:, None, :]
        s_new = (q[:, C:] @ rep(kc).transpose(-1, -2)) / math.sqrt(HD)
        a_new = torch.softmax(s_new.masked_fill(~keep, float("-inf")), -1)
        o = torch.cat([a_pre @ rep(v[:, :C]), a_new @ rep(vc)], 1).transpose(0, 1).reshape(T, D)
        x = x + o @ W[p + "self_attn.o_proj.weight"].T
        h2 = rms(x, W[p + "post_attention_layernorm.weight"])
        mlp = F.silu(h2 @ W[p + "mlp.gate_proj.weight"].T) * (h2 @ W[p + "mlp.up_proj.weight"].T)
        x = x + mlp @ W[p + "mlp.down_proj.weight"].T
    return rms(x, W["model.norm.weight"])                                  # 词表投影留给调用方，只算需要的位置


def logits_at(hidden, s, e):
    return hidden[s:e] @ W["model.embed_tokens.weight"].T                  # 输入输出共享词嵌入
# endregion model

# region data
# 每个样本：上下文里有 10 首验证集的诗；之后先“提起”第 4 首、再提起第 9 首（都是给出第一句、续写其余部分）。
# 只在“其余部分”上算损失：能从缓存里照抄，损失就低。
poems = [p["text"] for p in load_poems(17439) if p["split"] == "val" and len(p["text"]) >= 40]
enc = lambda s: tok.encode(s).ids


def sample(n):
    """上下文 = 10 首诗 + 第 4 首诗的第一句（相当于用户的第一个问题）；预填充到这里为止，缓存在这里被压缩。
    之后：第一次提起 = 第 4 首的其余部分；第二次提起 = 第 9 首的第一句 + 其余部分（压缩时还不知道会问它）。"""
    group = poems[10 * n:10 * n + 10]
    ids = []
    for t in group:
        ids += enc(t + "\n")
    a_first, _, a_tail = group[3].partition("。")
    b_first, _, b_tail = group[8].partition("。")
    a_at = sum(len(enc(t + "\n")) for t in group[:3])                    # 第 4 首在上下文里的位置
    a_span = (a_at, a_at + len(enc(a_first + "。")), a_at + len(enc(group[3] + "\n")))
    ids += enc(a_first + "。")
    C = len(ids)
    body_a = enc(a_tail + "\n")
    parts = {"A": (C, C + len(body_a)), "A 在上下文里": a_span}
    ids += body_a + enc(b_first + "。")
    body_b = enc(b_tail + "\n")
    parts["B"] = (len(ids), len(ids) + len(body_b))
    return torch.tensor(ids + body_b), C, parts


N_S = 6
SAMPLES = [sample(n) for n in range(N_S)]
print(f"{N_S} 个样本，上下文平均 {sum(c for _, c, _ in SAMPLES) / N_S:.0f} 个 token")


import time
CACHE = json.loads(args.cache.read_text()) if args.cache.exists() else {}
T0 = time.time()


def cached(name, fn):
    """每个配置算一次，结果存进缓存文件；超过 --max-seconds 就退出，下次接着算。"""
    if name not in CACHE:
        if args.max_seconds and time.time() - T0 > args.max_seconds:
            raise SystemExit("已用完 --max-seconds；再运行一次接着算")
        CACHE[name] = fn()
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        args.cache.write_text(json.dumps(CACHE, ensure_ascii=False))
    return CACHE[name]


def recall_loss(name, **kw):
    return cached(name, lambda: _recall_loss(**kw))


def _recall_loss(**kw):
    """返回第一次提起（A）和第二次提起（B）的平均损失。"""
    tot = {"A": 0.0, "B": 0.0}
    for ids, C, parts in SAMPLES:
        hidden = forward(ids, C, **kw)
        for name in ("A", "B"):
            s, e = parts[name]
            tot[name] += F.cross_entropy(logits_at(hidden, s - 1, e - 1), ids[s:e]).item()
    return tot["A"] / len(SAMPLES), tot["B"] / len(SAMPLES)


def no_context_loss():
    """对照：上下文换成另一组诗（里面没有这首），模型只能靠自己“猜”。"""
    tot = 0.0
    for n, (ids, C, parts) in enumerate(SAMPLES):
        other = poems[10 * ((n + 1) % N_S):10 * ((n + 1) % N_S) + 10]
        ctx = []
        for t in other:
            ctx += enc(t + "\n")
        s, e = parts["A"]
        a_first, _, _ = poems[10 * n + 3].partition("。")
        cue = enc(a_first + "。")
        seq = torch.tensor(ctx + cue + ids[s:e].tolist())
        C2 = len(ctx) + len(cue)
        hidden = forward(seq, C2)
        tot += F.cross_entropy(logits_at(hidden, C2 - 1, len(seq) - 1), seq[C2:]).item()
    return tot / len(SAMPLES)
# endregion data

full = recall_loss("完整缓存")
blind = cached("上下文里没有", no_context_loss)
print(f"完整缓存：第一次提起 {full[0]:.3f}，第二次提起 {full[1]:.3f}；上下文里没有这首诗时 {blind:.3f}")
print()

# region quant
def fake_quant(x, bits, dim, group=None):
    """非对称整数量化再反量化（每组记一个最小值和一个步长，KIVI 用的就是这种）。
    dim=-1：每个 token 一组（沿通道求最小、最大值）；dim=-2：每个通道一组（沿 token 求），
    group 给定时每 group 个 token 再分一组（KIVI 的做法）。"""
    levels = 2 ** bits - 1
    if dim == -2 and group:
        T = x.shape[-2]
        pad = (-T) % group
        xg = F.pad(x, (0, 0, 0, pad), mode="replicate").view(*x.shape[:-2], -1, group, x.shape[-1])
        lo, hi = xg.amin(-2, keepdim=True), xg.amax(-2, keepdim=True)
        step = (hi - lo).clamp_min(1e-8) / levels
        return (((xg - lo) / step).round() * step + lo).view(*x.shape[:-2], -1, x.shape[-1])[..., :T, :]
    lo, hi = x.amin(dim, keepdim=True), x.amax(dim, keepdim=True)
    step = (hi - lo).clamp_min(1e-8) / levels
    return ((x - lo) / step).round() * step + lo


def kivi(bits, residual=0):
    """KIVI：K 按通道（每 32 个 token 一组）、V 按 token；最近 residual 个 token 保持全精度。"""
    def f(l, k, v):
        n = k.shape[1] - residual
        kq, vq = k.clone(), v.clone()
        kq[:, :n], vq[:, :n] = fake_quant(k[:, :n], bits, -2, 32), fake_quant(v[:, :n], bits, -1)
        return kq, vq
    return f


def outlier_ratio():
    """离群通道：每层每个 KV 头里，“最大通道的均方根 ÷ 中位通道的均方根”，再取各层中位数。"""
    ids, C, _ = SAMPLES[0]
    kv = []
    forward(ids[:C + 1], C, probe=kv)
    ratio = lambda t: (lambda r: (r.amax(-1) / r.median(-1).values).median().item())(t.pow(2).mean(1).sqrt())
    rks, rvs = sorted(ratio(k) for k, _ in kv), sorted(ratio(v) for _, v in kv)
    return rks[L // 2], rvs[L // 2]


rk, rv = cached("离群", outlier_ratio)
print(f"K 每个头里最大通道的均方根是中位通道的 {rk:.1f} 倍，V 只有 {rv:.1f} 倍（各层中位数）")
QUANT = {
    "INT8，K、V 都按 token": lambda l, k, v: (fake_quant(k, 8, -1), fake_quant(v, 8, -1)),
    "INT4，K、V 都按 token": lambda l, k, v: (fake_quant(k, 4, -1), fake_quant(v, 4, -1)),
    "INT4，KIVI（K 按通道）": kivi(4),
    "INT2，K、V 都按 token": lambda l, k, v: (fake_quant(k, 2, -1), fake_quant(v, 2, -1)),
    "INT2，KIVI（K 按通道）": kivi(2),
    "INT2，KIVI，最近 32 个不量化": kivi(2, residual=32),
}
quant_rows = {}
for name, fn in QUANT.items():
    quant_rows[name] = recall_loss(name, compress=fn)
    print(f"{name:<22} 第一次提起 {quant_rows[name][0]:.3f}  第二次提起 {quant_rows[name][1]:.3f}")
# endregion quant

print()
# region evict
def budget_of(C, frac):
    return max(8, int(C * frac))


def keep_streaming(frac):
    """StreamingLLM：开头 4 个 + 最近的若干个。"""
    def f(l, a):
        C = a.shape[-1]
        b = budget_of(C, frac)
        keep = torch.zeros(HKV, C, dtype=torch.bool)
        keep[:, :4] = True
        keep[:, C - (b - 4):] = True
        return keep
    return f


def keep_h2o(frac):
    """H2O：预填充时累计被关注得最多的“重要 token”，加上最近一半预算的窗口。"""
    def f(l, a):
        C = a.shape[-1]
        b = budget_of(C, frac)
        recent = b // 2
        score = a.sum(1)                                                  # 每个 key 被所有 query（这组 7 个头）关注的总量
        score[:, C - recent:] = float("inf")
        keep = torch.zeros(HKV, C, dtype=torch.bool)
        keep.scatter_(1, score.topk(b, -1).indices, True)
        return keep
    return f


def keep_snapkv(frac, window=16):
    """SnapKV：只看上下文最后 window 个位置（“观察窗”，这里就是第一个问题）对前面的注意力，池化后取前 k 个。"""
    def f(l, a):
        C = a.shape[-1]
        b = budget_of(C, frac)
        score = a[:, C - window:, :].sum(1)
        score = F.max_pool1d(score[:, None], 7, 1, 3)[:, 0]               # 让被选中的 token 带上左右邻居
        score[:, C - window:] = float("inf")
        keep = torch.zeros(HKV, C, dtype=torch.bool)
        keep.scatter_(1, score.topk(b, -1).indices, True)
        return keep
    return f


evict_rows = {}
for frac in (0.5, 0.25, 0.1):
    for name, fn in (("StreamingLLM", keep_streaming), ("H2O", keep_h2o), ("SnapKV", keep_snapkv)):
        r = recall_loss(f"{name}|{frac}", select=fn(frac))
        evict_rows[f"{name}|{frac}"] = r
        print(f"留 {frac:>4.0%} 的 token  {name:<13} 第一次提起 {r[0]:.3f}  第二次提起 {r[1]:.3f}")
# endregion evict

# region evict-why
# 50% 预算下，各方法在上下文里留下了第 4 首诗的哪些部分（各层、各 KV 头平均）：第一句是“问题”直接匹配到的，
# 其余部分才是续写时真正要照抄的。
def kept_parts(fn):
    first = body = 0.0
    for ids, C, parts in SAMPLES[:2]:
        a0, a1, a2 = parts["A 在上下文里"]
        rec = []
        forward(ids[:C + 1], C, select=lambda l, a: rec.append(fn(l, a)) or rec[-1])
        m = torch.stack(rec).float()                                        # (层, KV 头, C)
        first += m[..., a0:a1].mean().item() / 2
        body += m[..., a1:a2].mean().item() / 2
    return first, body


why_rows = {}
for name, fn in (("StreamingLLM", keep_streaming), ("H2O", keep_h2o), ("SnapKV", keep_snapkv)):
    why_rows[name] = cached(f"why|{name}", lambda fn=fn: kept_parts(fn(0.5)))
    print(f"留 50%：{name:<13} 第 4 首的第一句留下 {why_rows[name][0]:5.1%}，其余部分留下 {why_rows[name][1]:5.1%}")
# endregion evict-why

print()
# region share
# 跨层共享（CLA 的做法）不训练直接用：后一半的层不存自己的 K、V，改用上一层的。
share_rows = {}
for name, layers in (("后一半的奇数层借用上一层", set(range(13, 24, 2))), ("所有奇数层借用上一层", set(range(1, 24, 2)))):
    share_rows[name] = recall_loss(name, share=layers)
    print(f"{name:<24} 第一次提起 {share_rows[name][0]:.3f}  第二次提起 {share_rows[name][1]:.3f}"
          f"（缓存省 {len(layers) / L:.0%}）")
# endregion share

if args.export:
    args.export.write_text(json.dumps({"full": full, "blind": blind, "quant": quant_rows, "evict": evict_rows,
                                       "share": share_rows, "outlier": [rk, rv], "why": why_rows}, indent=1, ensure_ascii=False),
                           encoding="utf-8")
    print("wrote", args.export)
