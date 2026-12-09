---
title: "附录 B：小模型复现（一）：数值与表示（notebook 在线查看）"
search: false
editLink: false
prev: false
next: false
pageClass: tinyllm-course
---

<!-- 本页由 scripts/build-tinyllm-code.py 根据 notebook 自动生成，请勿手改。 -->

::: tip 这是 notebook 的只读预览
[返回教案](/tinyllm/incidents-numerics) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/incidents-numerics.ipynb) · <a href="/tinyllm/notebooks/incidents-numerics.ipynb" download>下载 .ipynb</a> · <a href="/tinyllm/code/incidents-numerics.py" download>下载 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/incidents-numerics.ipynb)

下面的代码和输出与 notebook 文件完全一致。想修改、运行，请用 Colab 打开或下载到本地。
:::

::: v-pre
# 附录 B：小模型复现（一）：数值与表示

配套教案：https://lewislau86.github.io/tinyllm/incidents-numerics

从上到下运行即可（`python incidents-numerics.py`），CPU 上约半分钟（训练 3 个小模型）。需要安装 PyTorch 和 `tokenizers`。
这个文件是本附录代码的唯一来源：教案中的代码片段由 `# region 名字` / `# endregion 名字`
标记的区域直接引用，notebook 也由它生成（scripts/build-tinyllm-code.py）。

附录 A 的事故里，有四件不用大模型也能看到苗头：BF16 下的 RoPE、超大激活与注意力汇、
没见过的词元、批大小改变输出。本附录在第 17 章的代理模型上逐一量出来。
:::

<p class="nb-label">In [1]</p>

```python
import json
import math
import time
from dataclasses import dataclass

import torch
from torch import nn
from torch.nn import functional as F
from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

print("PyTorch", torch.__version__)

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
## 0. 实验对象

模型代码从第 12 章复制，尺寸是第 17 章的代理模型（词表 1024、宽度 64、2 层、4 个头），
训练用第 17 章的 WSD，峰值学习率 1e-2，240 步，3 个种子。注意力多了一个 `qk` 方法，只为后面量注意力权重，
前向计算和第 12 章相同。
:::

<p class="nb-label">In [2]</p>

```python
@dataclass
class TinyConfig:
    vocab_size: int = 1024
    d_model: int = 64
    n_layers: int = 2
    n_heads: int = 4
    context: int = 64
    rope_base: float = 10000.0

cfg = TinyConfig()
STEPS, BATCH, PEAK, SEEDS = 240, 16, 1e-2, (0, 1, 2)

poems = load_poems(6000)
train_poems = [p["text"] for p in poems if p["split"] == "train"]
val_poems = [p["text"] for p in poems if p["split"] == "val"]

def train_tokenizer(texts, vocab_size):
    tok = Tokenizer(models.BPE())
    tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tok.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(vocab_size=vocab_size, special_tokens=["<pad>", "<unk>", "<bos>", "<eos>"],
                                  initial_alphabet=pre_tokenizers.ByteLevel.alphabet(), show_progress=False)
    tok.train_from_iterator(texts, trainer)
    return tok

tokenizer = train_tokenizer(train_poems, cfg.vocab_size)
EOS = tokenizer.token_to_id("<eos>")

def rope_tables(context, head_dim, base):
    inv_freq = base ** (-torch.arange(0, head_dim, 2).float() / head_dim)
    angles = torch.arange(context).float()[:, None] * inv_freq
    return angles.cos(), angles.sin()

def apply_rope(x, cos, sin):
    x1, x2 = x[..., 0::2], x[..., 1::2]
    return torch.stack([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1).flatten(-2)

class CausalSelfAttention(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.n_heads = cfg.n_heads
        self.qkv = nn.Linear(cfg.d_model, 3 * cfg.d_model, bias=False)
        self.proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)

    def qk(self, x, cos, sin):
        B, T, D = x.shape
        q, k, v = (t.view(B, T, self.n_heads, D // self.n_heads).transpose(1, 2) for t in self.qkv(x).split(D, dim=-1))
        return apply_rope(q, cos, sin), apply_rope(k, cos, sin), v

    def forward(self, x, cos, sin):
        B, T, D = x.shape
        q, k, v = self.qk(x, cos, sin)
        y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        return self.proj(y.transpose(1, 2).reshape(B, T, D))

class SwiGLU(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        hidden = 8 * cfg.d_model // 3
        self.gate = nn.Linear(cfg.d_model, hidden, bias=False)
        self.up = nn.Linear(cfg.d_model, hidden, bias=False)
        self.down = nn.Linear(hidden, cfg.d_model, bias=False)

    def forward(self, x):
        return self.down(F.silu(self.gate(x)) * self.up(x))

class Block(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.norm1, self.attn = nn.RMSNorm(cfg.d_model), CausalSelfAttention(cfg)
        self.norm2, self.ffn = nn.RMSNorm(cfg.d_model), SwiGLU(cfg)

    def forward(self, x, cos, sin):
        x = x + self.attn(self.norm1(x), cos, sin)
        return x + self.ffn(self.norm2(x))

class TinyLLM(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.embed = nn.Embedding(cfg.vocab_size, cfg.d_model)
        self.blocks = nn.ModuleList(Block(cfg) for _ in range(cfg.n_layers))
        self.norm = nn.RMSNorm(cfg.d_model)
        cos, sin = rope_tables(cfg.context, cfg.d_model // cfg.n_heads, cfg.rope_base)
        self.register_buffer("cos", cos, persistent=False)
        self.register_buffer("sin", sin, persistent=False)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
        nn.init.normal_(self.embed.weight, std=cfg.d_model ** -0.5)
        with torch.no_grad():
            for b in self.blocks:
                b.attn.proj.weight.mul_((2 * cfg.n_layers) ** -0.5)
                b.ffn.down.weight.mul_((2 * cfg.n_layers) ** -0.5)

    def residual(self, idx):
        """每个 Block 之后的残差流：[第 1 层之后, 第 2 层之后, ...]"""
        x, out = self.embed(idx), []
        for block in self.blocks:
            x = block(x, self.cos[:idx.shape[1]], self.sin[:idx.shape[1]])
            out.append(x)
        return out

    def forward(self, idx):
        return self.norm(self.residual(idx)[-1]) @ self.embed.weight.T

def to_stream(texts):
    ids = []
    for t in texts:
        ids += tokenizer.encode(t).ids + [EOS]
    return torch.tensor(ids)

train_ids, val_ids = to_stream(train_poems), to_stream(val_poems)
T = cfg.context
val_x = val_ids[:(len(val_ids) - 1) // T * T].view(-1, T)
val_y = val_ids[1:(len(val_ids) - 1) // T * T + 1].view(-1, T)

plan = torch.Generator().manual_seed(1234)                  # batch 计划：只由这个生成器决定
starts = torch.randint(0, len(train_ids) - T - 1, (STEPS, BATCH), generator=plan)

def wsd(step):
    """第 17 章的 WSD：前 12.5% 线性预热，最后 20% 线性衰减到 0。"""
    warmup, decay_from = round(0.125 * STEPS), STEPS - int(0.2 * STEPS)
    return (step + 1) / warmup if step < warmup else (1.0 if step < decay_from else (STEPS - step) / (STEPS - decay_from))

def train(seed):
    torch.manual_seed(seed)                                  # 种子只决定初始参数
    model = TinyLLM(cfg)
    opt = torch.optim.AdamW([{"params": [p for p in model.parameters() if p.dim() >= 2], "weight_decay": 0.1},
                             {"params": [p for p in model.parameters() if p.dim() < 2], "weight_decay": 0.0}], lr=PEAK)
    for step in range(STEPS):
        for group in opt.param_groups:
            group["lr"] = PEAK * wsd(step)
        idx = starts[step][:, None] + torch.arange(T + 1)
        loss = F.cross_entropy(model(train_ids[idx[:, :-1]]).flatten(0, 1), train_ids[idx[:, 1:]].flatten())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    return model.eval()

@torch.no_grad()
def val_loss(model):
    return F.cross_entropy(model(val_x).flatten(0, 1), val_y.flatten()).item()

t0 = time.time()
trained = {seed: train(seed) for seed in SEEDS}
print(f"[计时，本机] 3 个模型各 {STEPS} 步，共 {time.time() - t0:.1f} 秒")
for seed, model in trained.items():
    print(f"种子 {seed}：验证损失 {val_loss(model):.3f}")
log = {}
```

```text
[计时，本机] 3 个模型各 240 步，共 16.2 秒
种子 0：验证损失 4.733
```

```text
种子 1：验证损失 4.757
种子 2：验证损失 4.754
```

::: v-pre
## 1. BF16 下的 RoPE

RoPE 的旋转角是“位置 × 频率”。如果位置本身用 BF16 存，4000 附近相邻两个整数就已经分不开了。
先看位置，再看注意力分数：同一对 q、k，相对距离固定为 3，把它们放到越来越远的绝对位置上，分数本该一模一样。
:::

<p class="nb-label">In [3]</p>

```python
def rotate(x, pos, angle_dtype, math_dtype, head_dim=32, base=10000.0):
    """把向量 x 转到位置 pos。angle_dtype：位置 × 频率在哪种精度里算；math_dtype：旋转本身在哪种精度里算。"""
    inv_freq = base ** (-torch.arange(0, head_dim, 2, dtype=torch.float64) / head_dim)
    angle = (torch.as_tensor(pos, dtype=torch.float64).to(angle_dtype)[..., None] * inv_freq.to(angle_dtype)).double()
    cos, sin = angle.cos().to(math_dtype), angle.sin().to(math_dtype)
    x = x.to(math_dtype)
    x1, x2 = x[..., 0::2], x[..., 1::2]
    return torch.stack([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1).flatten(-2).double()

for p in (255, 256, 257, 1000, 1001, 4000, 4003, 4007):
    print(f"位置 {p:5d} 存成 BF16 是 {torch.tensor(float(p)).bfloat16().item():7.0f}")

gen = torch.Generator().manual_seed(0)
q, k = torch.randn(256, 32, generator=gen), torch.randn(256, 32, generator=gen)   # 256 对随机的 q、k
DELTA = 3
SETTINGS = {"全程 FP32": (torch.float32, torch.float32),
            "角度 FP32、旋转 BF16": (torch.float32, torch.bfloat16),
            "位置也用 BF16": (torch.bfloat16, torch.bfloat16)}
POSITIONS = [2 ** e for e in range(4, 18)]                    # 16 … 131072
reference = (rotate(q, 10 + DELTA, torch.float64, torch.float64) * rotate(k, 10, torch.float64, torch.float64)).sum(-1)
rope_err = {}
for name, (ad, md) in SETTINGS.items():
    rope_err[name] = []
    for m in POSITIONS:
        score = (rotate(q, m + DELTA, ad, md) * rotate(k, m, ad, md)).sum(-1)
        rope_err[name].append((score - reference).abs().mean().item())
print(f"相对距离 {DELTA}，256 对 q、k；参考分数的平均绝对值 {reference.abs().mean():.2f}")
def pad(text, width):
    """按显示宽度补空格：汉字占两格。"""
    return text + " " * (width - sum(2 if ord(ch) > 0x2E80 else 1 for ch in text))
print(pad("绝对位置", 32) + "".join(f"{m:>8d}" for m in POSITIONS[::2]))
for name, errs in rope_err.items():
    print(pad(name + " 的平均误差", 32) + "".join(f"{e:8.3f}" for e in errs[::2]))
log["rope"] = {"positions": POSITIONS, "delta": DELTA, "error": rope_err,
               "ref_abs": reference.abs().mean().item()}
```

```text
位置   255 存成 BF16 是     255
位置   256 存成 BF16 是     256
位置   257 存成 BF16 是     256
位置  1000 存成 BF16 是    1000
位置  1001 存成 BF16 是    1000
位置  4000 存成 BF16 是    4000
位置  4003 存成 BF16 是    4000
位置  4007 存成 BF16 是    4000
相对距离 3，256 对 q、k；参考分数的平均绝对值 4.41
绝对位置                              16      64     256    1024    4096   16384   65536
全程 FP32 的平均误差               0.000   0.000   0.000   0.000   0.000   0.001   0.001
角度 FP32、旋转 BF16 的平均误差    0.019   0.020   0.021   0.021   0.020   0.021   0.020
位置也用 BF16 的平均误差           0.023   0.101   1.296   3.061   3.060   3.059   3.055
```

::: v-pre
## 2. 超大激活与注意力汇

训练好的模型里，量两件事：残差流里有没有某个维度在某些 token 上特别大；注意力有没有集中落在某些位置或某些 token 上。
:::

<p class="nb-label">In [4]</p>

```python
PUNCT = {tokenizer.encode(c).ids[0] for c in "，。"} | {EOS}
is_punct = torch.tensor([[t in PUNCT for t in row] for row in val_x.tolist()])

@torch.no_grad()
def attention_weights(model, x):
    """每层每个头的注意力权重 [层][B, 头, T, T]。"""
    maps, h = [], model.embed(x)
    for block in model.blocks:
        q, k, _ = block.attn.qk(block.norm1(h), model.cos, model.sin)
        s = q @ k.transpose(-2, -1) / math.sqrt(q.shape[-1])
        maps.append(s.masked_fill(torch.ones(T, T, dtype=torch.bool).triu(1), float("-inf")).softmax(-1))
        h = block(h, model.cos, model.sin)
    return maps

def describe(model):
    with torch.no_grad():
        x = model.residual(val_x)[-1]                        # 最后一层之后的残差流 [B, T, d]
    size = x.abs()
    dim = int(size.amax(dim=(0, 1)).argmax())                # 出现最大值的那个维度
    by_token = {}
    for tid, v in zip(val_x.flatten().tolist(), x[..., dim].flatten().tolist()):
        by_token.setdefault(tid, []).append(v)
    top = sorted(((sum(v) / len(v), tid) for tid, v in by_token.items() if len(v) >= 20), key=lambda t: -abs(t[0]))[:3]
    maps = attention_weights(model, val_x)
    uniform = sum(1 / (t + 1) for t in range(8, T)) / (T - 8)   # 均匀分配时，第 8 个位置以后的查询落在位置 0 上的平均份额
    to_first = max(a[:, :, 8:, 0].mean(dim=(0, 2)).max().item() for a in maps)
    to_punct = max((a * is_punct[:, None, None, :]).sum(-1)[:, :, 8:].mean(dim=(0, 2)).max().item() for a in maps)
    return {"ratio": size.max().item() / size.median().item(), "dim": dim,
            "top": [("<eos>" if tid == EOS else tokenizer.decode([tid]), round(m, 1)) for m, tid in top],
            "to_first": to_first, "uniform": uniform, "to_punct": to_punct}

print(f"验证集里标点和 <eos> 占 {is_punct.float().mean():.0%} 的位置")
massive = {}
for seed, model in trained.items():
    d = massive[seed] = describe(model)
    tops = "、".join(f"{tok} {v:+.0f}" for tok, v in d["top"])
    print(f"种子 {seed}：残差流最大值 / 中位数 = {d['ratio']:4.1f}，在第 {d['dim']:2d} 维；这一维平均最大的 token：{tops}")
    print(f"        注意力落在位置 0 的份额最多 {d['to_first']:.3f}（均匀分配是 {d['uniform']:.3f}）；"
          f"落在标点和 <eos> 上的份额最多 {d['to_punct']:.0%}")

with torch.no_grad():
    x0 = trained[0].residual(val_x)[-1]
dim0 = massive[0]["dim"]
log["massive"] = {"dim": dim0, "per_dim_punct": x0[is_punct].abs().mean(0).tolist(),
                  "per_dim_other": x0[~is_punct].abs().mean(0).tolist(), "seeds": massive}
```

```text
验证集里标点和 <eos> 占 15% 的位置
```

```text
种子 0：残差流最大值 / 中位数 = 27.9，在第 42 维；这一维平均最大的 token：， +78、<eos> +60、。 +46
        注意力落在位置 0 的份额最多 0.034（均匀分配是 0.036）；落在标点和 <eos> 上的份额最多 84%
```

```text
种子 1：残差流最大值 / 中位数 = 20.9，在第 47 维；这一维平均最大的 token：<eos> -64、， -60、。 -42
        注意力落在位置 0 的份额最多 0.036（均匀分配是 0.036）；落在标点和 <eos> 上的份额最多 71%
```

```text
种子 2：残差流最大值 / 中位数 = 17.5，在第 62 维；这一维平均最大的 token：。 +42、<eos> +41、， +40
        注意力落在位置 0 的份额最多 0.035（均匀分配是 0.036）；落在标点和 <eos> 上的份额最多 82%
```

::: v-pre
## 3. 没见过的词元

字节级 BPE 的初始字母表有 256 个字节，词表里一定有它们；可唐诗里几乎没有英文字母和阿拉伯数字。
数一数：词表里有多少个 token 在训练流里一次都没出现？它们的嵌入训练完是什么样子？
:::

<p class="nb-label">In [5]</p>

```python
counts = torch.bincount(train_ids, minlength=cfg.vocab_size)
unseen = counts == 0
print(f"词表 {cfg.vocab_size} 个 token，训练流里一次都没出现的 {int(unseen.sum())} 个，例如：",
      " ".join(tokenizer.id_to_token(int(i)) for i in unseen.nonzero().flatten()[3:15]))

for seed, model in trained.items():
    E = model.embed.weight.detach()
    center = E[unseen].mean(0)
    cos = F.cosine_similarity(E, center[None], dim=1)
    pick = cos.argsort(descending=True)[:int(unseen.sum())]   # 只看嵌入：离“没见过的中心”最近的那些
    print(f"种子 {seed}：嵌入长度中位数 见过的 {E[~unseen].norm(dim=1).median():.2f}、没见过的 {E[unseen].norm(dim=1).median():.2f}；"
          f"和中心的余弦 见过的 {cos[~unseen].median():.2f}、没见过的 {cos[unseen].median():.2f}；"
          f"按余弦挑 {len(pick)} 个，{int(unseen[pick].sum())} 个确实没见过")
```

```text
词表 1024 个 token，训练流里一次都没出现的 189 个，例如： ! " # $ % & ' ( ) * + ,
种子 0：嵌入长度中位数 见过的 1.12、没见过的 1.72；和中心的余弦 见过的 0.02、没见过的 0.89；按余弦挑 189 个，187 个确实没见过
种子 1：嵌入长度中位数 见过的 1.12、没见过的 1.71；和中心的余弦 见过的 0.01、没见过的 0.89；按余弦挑 189 个，187 个确实没见过
种子 2：嵌入长度中位数 见过的 1.12、没见过的 1.73；和中心的余弦 见过的 0.03、没见过的 0.89；按余弦挑 189 个，187 个确实没见过
```

::: v-pre
## 4. 批大小会不会改变输出

同一段输入，单独算一次，和放进 64 条一起算一次，logits 逐位相同吗？
:::

<p class="nb-label">In [6]</p>

```python
model = trained[0]
prompts = torch.stack([val_ids[s + 1:s + 5] for s in (val_ids[:-40] == EOS).nonzero().flatten()[:64]])
with torch.no_grad():
    alone = torch.stack([model(prompts[i:i + 1])[0, -1] for i in range(len(prompts))])
    together = model(prompts)[:, -1]
diff = (alone - together).abs().amax(dim=1)
print(f"64 个提示：单独算和一起算，最后一个位置的 logits 逐位相同的 {int((diff == 0).sum())} 个，最大差 {diff.max():.1e}")

W = torch.randn(1024, 64, generator=torch.Generator().manual_seed(0))
X = torch.randn(64, 64, generator=torch.Generator().manual_seed(1))
for rows in (1, 2, 64):
    print(f"同一行向量乘同一个矩阵，一次算 {rows:2d} 行：第 0 行和单独算的最大差 {((X[:rows] @ W.T)[0] - X[:1] @ W.T).abs().max():.1e}")

@torch.no_grad()
def greedy(batch, n=24):
    x = batch.clone()
    for _ in range(n):
        x = torch.cat([x, model(x)[:, -1].argmax(-1, keepdim=True)], dim=1)
    return x[:, batch.shape[1]:]

solo = torch.cat([greedy(prompts[i:i + 1]) for i in range(len(prompts))])
print(f"贪心续写 24 个 token：单独跑和 64 条一起跑，结果不同的 {int((solo != greedy(prompts)).any(1).sum())} 条")

with torch.no_grad():
    top2 = model(val_x).flatten(0, 1).topk(2, dim=-1).values
gap = top2[:, 0] - top2[:, 1]
for thr in (1e-5, 1e-3, 3e-2):
    share = (gap < thr).float().mean().item()
    print(f"第一名和第二名的 logit 差小于 {thr:g} 的位置占 {share:.3%}；写 1000 个 token 至少碰上一次的概率 {1 - (1 - share) ** 1000:.0%}")
log["gap"] = sorted(gap.tolist())[:: max(1, len(gap) // 2000)]
```

```text
64 个提示：单独算和一起算，最后一个位置的 logits 逐位相同的 54 个，最大差 1.9e-06
同一行向量乘同一个矩阵，一次算  1 行：第 0 行和单独算的最大差 0.0e+00
同一行向量乘同一个矩阵，一次算  2 行：第 0 行和单独算的最大差 3.8e-06
同一行向量乘同一个矩阵，一次算 64 行：第 0 行和单独算的最大差 5.7e-06
```

```text
贪心续写 24 个 token：单独跑和 64 条一起跑，结果不同的 0 条
第一名和第二名的 logit 差小于 1e-05 的位置占 0.000%；写 1000 个 token 至少碰上一次的概率 0%
第一名和第二名的 logit 差小于 0.001 的位置占 0.164%；写 1000 个 token 至少碰上一次的概率 81%
第一名和第二名的 logit 差小于 0.03 的位置占 7.535%；写 1000 个 token 至少碰上一次的概率 100%
```

<p class="nb-label">In [7]</p>

```python
with open("incidents_numerics_log.json", "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False)
```

