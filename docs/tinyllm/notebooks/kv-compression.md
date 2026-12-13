---
title: "第 45 章：KV 缓存压缩：量化、淘汰与跨层共享（notebook 在线查看）"
search: false
editLink: false
prev: false
next: false
pageClass: tinyllm-course
---

<!-- 本页由 scripts/build-tinyllm-code.py 根据 notebook 自动生成，请勿手改。 -->

::: tip 这是 notebook 的只读预览
[返回教案](/tinyllm/kv-compression) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/kv-compression.ipynb) · <a href="/tinyllm/notebooks/kv-compression.ipynb" download>下载 .ipynb</a> · <a href="/tinyllm/code/kv-compression.py" download>下载 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/kv-compression.ipynb)

下面的代码和输出与 notebook 文件完全一致。想修改、运行，请用 Colab 打开或下载到本地。
:::

::: v-pre
# 第 45 章：KV 缓存压缩：量化、淘汰与跨层共享

配套教案：https://lewislau86.github.io/tinyllm/kv-compression

从上到下运行即可（`python kv-compression.py`），CPU 上约 100 秒（大部分是训练 4 个小模型）。
需要安装 PyTorch 和 `tokenizers`。
这个文件是本章代码的唯一来源：教案中的代码片段由 `# region 名字` / `# endregion 名字`
标记的区域直接引用，notebook 也由它生成（scripts/build-tinyllm-code.py）。

本章不改模型、只改“缓存里存什么”：K、V 用更少的位数存（量化），只留一部分 token（淘汰），
或者让两层共用一份（跨层共享，这一项要重新训练）。都是模拟：报告质量和字节数，不报告速度。
:::

<p class="nb-label">In [1]</p>

```python
import copy
import json
import math

import torch
from torch import nn
from torch.nn import functional as F
from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

print("PyTorch", torch.__version__)
log = {}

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
```

```text
PyTorch 2.14.1+cpu
```

::: v-pre
## 1. 研究对象：第 12 章的基线模型，外加两种“缓存减半”的结构

模型与第 30 章相同（第 12 章的配置，训练 300 步），只是把 `qkv` 拆成 `q` 和 `kv` 两个线性层，并多了两个开关：
`kv_heads`（第 6 章的 GQA，几个 query 头共用一组 K、V）和 `share`（这一层不算自己的 K、V，直接用上一层的，
即跨层注意力 CLA）。注意力统一经过全局函数 `ATTN(层号, q, k, v)`，后面的量化和淘汰都在这里插入。
:::

<p class="nb-label">In [2]</p>

```python
poems = load_poems(6000)
train_poems = [p["text"] for p in poems if p["split"] == "train"]
val_poems = [p["text"] for p in poems if p["split"] == "val"]

V, D, L, H, CTX = 4096, 128, 4, 4, 64
HD = D // H
tok = Tokenizer(models.BPE())
tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tok.decoder = decoders.ByteLevel()
tok.train_from_iterator(train_poems, trainers.BpeTrainer(
    vocab_size=V, special_tokens=["<pad>", "<unk>", "<bos>", "<eos>"],
    initial_alphabet=pre_tokenizers.ByteLevel.alphabet(), show_progress=False))
EOS = tok.token_to_id("<eos>")

def sdpa(layer, q, k, v):
    return F.scaled_dot_product_attention(q, k, v, is_causal=True)

ATTN = sdpa

def rope_tables(context, head_dim, base=10000.0):
    theta = base ** (-torch.arange(0, head_dim, 2).float() / head_dim)
    angle = torch.arange(context).float()[:, None] * theta
    return angle.cos(), angle.sin()

def apply_rope(x, cos, sin):
    T = x.shape[-2]
    cos, sin = cos[:T], sin[:T]
    x1, x2 = x[..., 0::2], x[..., 1::2]
    return torch.stack([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1).flatten(-2)

class Block(nn.Module):
    def __init__(self, layer, kv_heads=H, share=False):
        super().__init__()
        self.layer, self.kv_heads, self.share = layer, kv_heads, share
        self.norm1, self.norm2 = nn.RMSNorm(D), nn.RMSNorm(D)
        self.q = nn.Linear(D, D, bias=False)
        self.kv = None if share else nn.Linear(D, 2 * kv_heads * HD, bias=False)
        self.proj = nn.Linear(D, D, bias=False)
        self.gate = nn.Linear(D, 8 * D // 3, bias=False)
        self.up = nn.Linear(D, 8 * D // 3, bias=False)
        self.down = nn.Linear(8 * D // 3, D, bias=False)

    def forward(self, x, cos, sin, prev_kv):
        B, T, _ = x.shape
        h = self.norm1(x)
        q = apply_rope(self.q(h).view(B, T, H, HD).transpose(1, 2), cos, sin)
        if self.share:                                      # 跨层共享：直接拿上一层缓存里的 K、V
            k, v = prev_kv
        else:
            k, v = (t.view(B, T, self.kv_heads, HD).transpose(1, 2) for t in self.kv(h).split(self.kv_heads * HD, -1))
            k = apply_rope(k, cos, sin)
        g = H // k.shape[1]                                 # GQA：每组 K、V 给 g 个 query 头用
        y = ATTN(self.layer, q, k.repeat_interleave(g, 1), v.repeat_interleave(g, 1))
        x = x + self.proj(y.transpose(1, 2).reshape(B, T, D))
        h = self.norm2(x)
        return x + self.down(F.silu(self.gate(h)) * self.up(h)), (k, v)

class Tiny(nn.Module):
    def __init__(self, kv_heads=H, share_layers=()):
        super().__init__()
        self.embed = nn.Embedding(V, D)
        self.blocks = nn.ModuleList(Block(i, kv_heads, i in share_layers) for i in range(L))
        self.norm = nn.RMSNorm(D)
        cos, sin = rope_tables(CTX, HD)
        self.register_buffer("cos", cos, persistent=False)
        self.register_buffer("sin", sin, persistent=False)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
        nn.init.normal_(self.embed.weight, std=D ** -0.5)
        with torch.no_grad():
            for b in self.blocks:
                b.proj.weight.mul_((2 * L) ** -0.5)
                b.down.weight.mul_((2 * L) ** -0.5)

    def forward(self, idx):
        x, kv = self.embed(idx), None
        for b in self.blocks:
            x, kv = b(x, self.cos, self.sin, kv)
        return self.norm(x) @ self.embed.weight.T          # 输出层与嵌入表共享权重

    def cache_numbers(self):
        """每个 token 要缓存多少个数：只有自己算 K、V 的层才占缓存。"""
        return sum(2 * b.kv_heads * HD for b in self.blocks if not b.share)

def to_stream(texts):
    ids = []
    for t in texts:
        ids += tok.encode(t).ids + [EOS]
    return torch.tensor(ids)

train_ids, val_ids = to_stream(train_poems), to_stream(val_poems)
```

<p class="nb-label">In [3]</p>

```python
def train_model(seed, steps=300, batch=32, **arch):
    torch.manual_seed(seed)                                 # 种子只决定初始参数
    model = Tiny(**arch)
    plan = torch.Generator().manual_seed(1234)              # batch 顺序对所有模型相同
    starts = torch.randint(0, len(train_ids) - CTX - 1, (steps, batch), generator=plan)
    opt = torch.optim.AdamW([{"params": [p for p in model.parameters() if p.dim() >= 2], "weight_decay": 0.1},
                             {"params": [p for p in model.parameters() if p.dim() < 2], "weight_decay": 0.0}], lr=3e-3)
    for step in range(steps):
        idx = starts[step][:, None] + torch.arange(CTX + 1)
        out = model(train_ids[idx[:, :-1]])
        loss = F.cross_entropy(out.view(-1, V), train_ids[idx[:, 1:]].view(-1))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    return model.eval()

SEEDS = (0, 1)
base = {s: train_model(s) for s in SEEDS}
```

<p class="nb-label">In [4]</p>

```python
n_val = (len(val_ids) - 1) // CTX
val_x = val_ids[: n_val * CTX].view(n_val, CTX)
val_y = val_ids[1: n_val * CTX + 1].view(n_val, CTX)

@torch.no_grad()
def val_loss(model, attn=sdpa):
    """验证集上每个 token 的平均损失；attn 替换每层的注意力（压缩后的缓存）。"""
    global ATTN
    ATTN, total = attn, 0.0
    try:
        for i in range(0, n_val, 64):
            out = model(val_x[i:i + 64])
            total += F.cross_entropy(out.reshape(-1, V), val_y[i:i + 64].reshape(-1), reduction="sum").item()
    finally:
        ATTN = sdpa
    return total / (n_val * CTX)

base_loss = {s: val_loss(m) for s, m in base.items()}
print(f"验证集 {n_val} 段 × {CTX} 个 token；基线验证损失 " + "  ".join(f"种子 {s}：{v:.4f}" for s, v in base_loss.items()))

def delta(attn, models=base):
    """压缩后的损失减去原来的损失，对各个种子取平均。"""
    return sum(val_loss(m, attn) - base_loss[s] for s, m in models.items()) / len(models)
```

```text
验证集 191 段 × 64 个 token；基线验证损失 种子 0：5.6376  种子 1：5.5646
```

::: v-pre
## 2. K 和 V 长得不一样

第 30 章把 K、V 都按“每个 token、每个头一组”量化。先看看这样分组合不合适：
每层、每个头里，各个通道（每头 32 维中的每一维）在所有 token 上的均方根差多少。
:::

<p class="nb-label">In [5]</p>

```python
@torch.no_grad()
def channel_rms(model):
    rec = {}
    def grab(layer, q, k, v):
        rec[layer] = (k.pow(2).mean((0, 2)).sqrt(), v.pow(2).mean((0, 2)).sqrt())   # [头, 通道]
        return sdpa(layer, q, k, v)
    global ATTN
    ATTN = grab
    try:
        model(val_x[:64])                                   # 一个 batch 就够
    finally:
        ATTN = sdpa
    ratio = lambda r: (r.amax(-1) / r.median(-1).values).mean().item()
    return {l: (ratio(k), ratio(v)) for l, (k, v) in rec.items()}

ratios = channel_rms(base[0])
for l, (rk, rv) in ratios.items():
    print(f"第 {l} 层：K 最大通道 / 中位通道 {rk:4.1f} 倍   V {rv:4.1f} 倍")
log["ratios"] = ratios
```

```text
第 0 层：K 最大通道 / 中位通道  1.4 倍   V  1.7 倍
第 1 层：K 最大通道 / 中位通道  3.2 倍   V  2.2 倍
第 2 层：K 最大通道 / 中位通道  2.5 倍   V  1.8 倍
第 3 层：K 最大通道 / 中位通道  1.9 倍   V  1.7 倍
```

::: v-pre
## 3. 量化：按 token 还是按通道

KIVI 的做法：**K 按通道**量化（每个通道、每一组 token 算最小值和步长；论文每组 32 个，本章上下文短，取 16），
**V 按 token** 量化；一组攒满之前，这一组先用全精度存着（残差窗口，这里就等于组大小）。所以对位置 $t$ 的 query 来说，已经攒满的组读量化后的值，
最后那个没攒满的组读原值。都用非对称量化（最小值 + 步长）。
:::

<p class="nb-label">In [6]</p>

```python
def fake_quant(x, bits, dim):
    """非对称量化再还原：沿 dim 求最小、最大值。dim=-1：每个 token 一组；dim=-2：每个通道一组。"""
    lo, hi = x.amin(dim, keepdim=True), x.amax(dim, keepdim=True)
    step = (hi - lo).clamp_min(1e-8) / (2 ** bits - 1)
    return ((x - lo) / step).round() * step + lo

def per_token(bits):
    def attn(layer, q, k, v):
        return sdpa(layer, q, fake_quant(k, bits, -1), fake_quant(v, bits, -1))
    return attn

def kivi(bits, group=16, k_per_channel=True):
    """K 每 group 个 token、每个通道一组；V 每个 token 一组。query t 只读“已经攒满的组”的量化值，
    最后那个没攒满的组读原值（残差窗口）。k_per_channel=False 时 K 也按 token 量化，只保留残差窗口，用来对照。"""
    def attn(layer, q, k, v):
        B, Hh, T, d = k.shape
        if k_per_channel:
            kq = fake_quant(k.view(B, Hh, T // group, group, d), bits, -2).view(B, Hh, T, d)
        else:
            kq = fake_quant(k, bits, -1)
        vq = fake_quant(v, bits, -1)
        full = (torch.arange(T)[None, :] // group + 1) * group <= torch.arange(T)[:, None] + 1   # [query t, key j]：j 的组已满
        causal = torch.ones(T, T, dtype=torch.bool).tril()
        s = torch.where(full, q @ kq.transpose(-1, -2), q @ k.transpose(-1, -2)) / math.sqrt(d)
        p = torch.softmax(s.masked_fill(~causal, float("-inf")), -1)
        return (p * full) @ vq + (p * ~full) @ v
    return attn

quant = {}
for name, attn in [("INT8 按 token", per_token(8)), ("INT4 按 token", per_token(4)), ("INT4 KIVI", kivi(4)),
                   ("INT2 按 token", per_token(2)), ("INT2 按 token + 残差窗口", kivi(2, k_per_channel=False)),
                   ("INT2 KIVI", kivi(2))]:
    quant[name] = delta(attn)
    print(f"{name:<18} 验证损失 {quant[name]:+.4f}")
log["quant"] = quant
```

```text
INT8 按 token       验证损失 +0.0000
```

```text
INT4 按 token       验证损失 +0.0009
```

```text
INT4 KIVI          验证损失 +0.0003
```

```text
INT2 按 token       验证损失 +0.0799
```

```text
INT2 按 token + 残差窗口 验证损失 +0.0187
```

```text
INT2 KIVI          验证损失 +0.0094
```

::: v-pre
## 4. 淘汰：每个 query 只能看 b 个 key

三种挑法，预算都是 b 个 key（位置 $t<b$ 时本来就不超预算，不受影响）：
- **只留最近**：滑动窗口；
- **StreamingLLM**：开头 2 个 + 最近 b−2 个；
- **H2O**：最近 b/2 个，加上“此前被关注得最多”的 b/2 个（按前面各个 query 的完整注意力累计，不含当前 query 自己）。
:::

<p class="nb-label">In [7]</p>

```python
def evict(budget, how):
    def attn(layer, q, k, v):
        T, d = q.shape[-2], q.shape[-1]
        s = q @ k.transpose(-1, -2) / math.sqrt(d)
        causal = torch.ones(T, T, dtype=torch.bool).tril()
        dist = torch.arange(T)[:, None] - torch.arange(T)[None, :]       # query t 到 key j 的距离
        if how == "最近":
            keep = causal & (dist < budget)
        elif how == "StreamingLLM":
            keep = causal & ((dist < budget - 2) | (torch.arange(T)[None, :] < 2))
        else:                                                             # H2O
            p = torch.softmax(s.masked_fill(~causal, float("-inf")), -1)
            acc = p.cumsum(-2) - p                                       # 第 t 个 query 之前的各个 query 分给每个 key 的注意力之和
            recent = causal & (dist < budget // 2)
            score = acc.masked_fill(~causal | recent, -1.0)
            top = score.topk(budget - budget // 2, -1).indices
            heavy = torch.zeros_like(s, dtype=torch.bool).scatter_(-1, top, True) & causal
            keep = recent | heavy
        p = torch.softmax(s.masked_fill(~keep, float("-inf")), -1)
        return p @ v
    return attn

evict_rows = {}
for budget in (32, 16, 8):
    for how in ("最近", "StreamingLLM", "H2O"):
        evict_rows[f"{how}|{budget}"] = delta(evict(budget, how))
    print(f"每个 query 最多看 {budget:>2} 个 key：" + "  ".join(f"{h} {evict_rows[f'{h}|{budget}']:+.3f}"
                                                   for h in ("最近", "StreamingLLM", "H2O")))
log["evict"] = evict_rows
```

```text
每个 query 最多看 32 个 key：最近 +0.010  StreamingLLM +0.011  H2O +0.001
```

```text
每个 query 最多看 16 个 key：最近 +0.013  StreamingLLM +0.015  H2O +0.024
```

```text
每个 query 最多看  8 个 key：最近 +0.040  StreamingLLM +0.084  H2O +0.350
```

::: v-pre
## 5. 跨层共享：不训练直接用，和训练出来的

先在训练好的基线上硬改：第 1、3 层不用自己的 K、V，改用第 0、2 层的。再从头训练两个缓存同样减半的模型：
CLA（第 1、3 层共享上一层的 K、V）和 GQA（4 个 query 头共用 2 组 K、V）。三者每个 token 缓存的数一样多。
:::

<p class="nb-label">In [8]</p>

```python
def borrow_prev(model):
    """不训练：把第 1、3 层改成直接用上一层的 K、V（参数照搬，第 1、3 层自己的 K、V 投影闲置）。"""
    m = copy.deepcopy(model)
    for i in (1, 3):
        m.blocks[i].share = True
    return m

share_rows = {"不训练，直接借用上一层": sum(val_loss(borrow_prev(m)) - base_loss[s] for s, m in base.items()) / len(base)}
cla = train_model(0, share_layers=(1, 3))
gqa = train_model(0, kv_heads=2)
for name, m in (("基线（每层 4 组 K、V）", base[0]), ("CLA：第 1、3 层共享上一层", cla), ("GQA：每层 2 组 K、V", gqa)):
    n_par = sum(p.numel() for p in m.parameters())
    share_rows[name] = val_loss(m) - base_loss[0]
    print(f"{name:<22} 参数 {n_par:,}  每个 token 缓存 {m.cache_numbers()} 个数  验证损失 {val_loss(m):.4f}")
print(f"不训练，直接借用上一层         每个 token 缓存 {borrow_prev(base[0]).cache_numbers()} 个数  "
      f"验证损失比基线 {share_rows['不训练，直接借用上一层']:+.4f}（{len(base)} 个种子平均）")
log["share"] = share_rows
```

```text
基线（每层 4 组 K、V）         参数 1,311,360  每个 token 缓存 1024 个数  验证损失 5.6376
```

```text
CLA：第 1、3 层共享上一层       参数 1,245,824  每个 token 缓存 512 个数  验证损失 5.6471
```

```text
GQA：每层 2 组 K、V         参数 1,245,824  每个 token 缓存 512 个数  验证损失 5.6477
不训练，直接借用上一层         每个 token 缓存 512 个数  验证损失比基线 +0.7053（2 个种子平均）
```

::: v-pre
## 6. 叠起来算账

每个 token 的缓存字节 = 缓存的数 × 每个数的字节（量化时每组再加 2 字节的最小值和 2 字节的步长）。
用本章的模型和 Llama 3 8B（32 层、8 组 K、V、每头 128 维）各算一次。
:::

<p class="nb-label">In [9]</p>

```python
def per_token_bytes(numbers, bits, group_elems):
    return numbers * bits / 8 + (numbers / group_elems) * 4 * (bits < 16)

for name, numbers, gsize in (("本章模型", 2 * L * H * HD, HD), ("Llama 3 8B", 2 * 32 * 8 * 128, 128)):
    rows = [("BF16", numbers, 16), ("INT8", numbers, 8), ("INT4", numbers, 4), ("跨层共享 + INT4", numbers // 2, 4)]
    print(f"{name}：" + "  ".join(f"{n} {per_token_bytes(c, b, gsize) / 1024:6.2f} KiB" for n, c, b in rows))
```

```text
本章模型：BF16   2.00 KiB  INT8   1.12 KiB  INT4   0.62 KiB  跨层共享 + INT4   0.31 KiB
Llama 3 8B：BF16 128.00 KiB  INT8  66.00 KiB  INT4  34.00 KiB  跨层共享 + INT4  17.00 KiB
```

<p class="nb-label">In [10]</p>

```python
with open("kv_compression_log.json", "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False)
print("已写出 kv_compression_log.json")
```

```text
已写出 kv_compression_log.json
```

