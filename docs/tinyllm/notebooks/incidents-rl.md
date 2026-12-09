---
title: "附录 D：小模型复现（三）：强化学习里的熵与训推不一致（notebook 在线查看）"
search: false
editLink: false
prev: false
next: false
pageClass: tinyllm-course
---

<!-- 本页由 scripts/build-tinyllm-code.py 根据 notebook 自动生成，请勿手改。 -->

::: tip 这是 notebook 的只读预览
[返回教案](/tinyllm/incidents-rl) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/incidents-rl.ipynb) · <a href="/tinyllm/notebooks/incidents-rl.ipynb" download>下载 .ipynb</a> · <a href="/tinyllm/code/incidents-rl.py" download>下载 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/incidents-rl.ipynb)

下面的代码和输出与 notebook 文件完全一致。想修改、运行，请用 Colab 打开或下载到本地。
:::

::: v-pre
# 附录 D：小模型复现（三）：强化学习里的熵与训推不一致

配套教案：https://lewislau86.github.io/tinyllm/incidents-rl

从上到下运行即可（`python incidents-rl.py`），CPU 上约一分钟。需要安装 PyTorch 和 `tokenizers`。
这个文件是本附录代码的唯一来源：教案中的代码片段由 `# region 名字` / `# endregion 名字`
标记的区域直接引用，notebook 也由它生成（scripts/build-tinyllm-code.py）。

附录 A 的最后几件事故发生在强化学习阶段：策略的熵很快塌下去，以及采样用的推理引擎和训练用的框架
给同一个 token 算出不同的概率。本附录在一个能在 CPU 上几秒跑完的 GRPO 任务上把两件事都量出来。
:::

<p class="nb-label">In [1]</p>

```python
import json
import math
import time
import copy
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

先训练一个基座：附录 B 的代理模型（词表 1024、宽度 64、2 层），种子 0，240 步。再在它上面做 GRPO（第 43 章）。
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
base = train(0)
print(f"[计时，本机] 预训练 {STEPS} 步 {time.time() - t0:.1f} 秒，验证损失 {val_loss(base):.3f}")
```

```text
[计时，本机] 预训练 240 步 6.4 秒，验证损失 4.733
```

::: v-pre
## 1. 任务：一句五言，押 an 或 ang

提示是 `<eos>` 加一个首字；模型往后写 7 个 token。第一句恰好五个汉字、后面跟着标点，并且末字在下面这个韵脚表里，奖励 1，否则 0。
韵脚表是按普通话 an、ang 两个韵手工列的常见字，只为让奖励能由程序判定。
:::

<p class="nb-label">In [3]</p>

```python
def pad(text, width):
    """按显示宽度补空格：汉字占两格。"""
    return text + " " * (width - sum(2 if ord(ch) > 0x2E80 else 1 for ch in text))

RHYME = set("光霜乡长香阳方黄堂凉忙江苍茫伤望扬王羊廊床窗裳章常场肠张狂芳航央良强墙浆量疆桑殇"
            "山间还关年天边前烟船看残寒安难闲眠泉田颜川禅弦言然钱仙传园连帆弯")
FIRST = [tokenizer.encode(c).ids[0] for c in "山春秋风云月日花水江白青孤高明清一不何万千天人" if len(tokenizer.encode(c).ids) == 1]
NEW = 7

def first_line(ids):
    text = tokenizer.decode(ids)
    return text.split("，")[0].split("。")[0], ("，" in text or "。" in text)

def reward(ids):
    line, closed = first_line(ids)
    return float(closed and len(line) == 5 and all("一" <= ch <= "鿿" for ch in line) and line[-1] in RHYME)

def head_logits(model, x, head_bf16=False):
    h = model.norm(model.residual(x)[-1])
    if head_bf16:                                            # 只把输出层的矩阵乘放到 BF16 里算
        return (h.bfloat16() @ model.embed.weight.bfloat16().T).float()
    return h @ model.embed.weight.T

@torch.no_grad()
def sample(model, prompts, gen, head_bf16=False):
    """逐个 token 采样 NEW 个，返回序列和采样端给每个新 token 的对数概率。"""
    x, logps = prompts.clone(), []
    for _ in range(NEW):
        lp = head_logits(model, x, head_bf16)[:, -1].log_softmax(-1)
        nxt = torch.multinomial(lp.exp(), 1, generator=gen)
        logps.append(lp.gather(1, nxt))
        x = torch.cat([x, nxt], dim=1)
    return x, torch.cat(logps, dim=1)

def quantize(model, bits):
    """按张量对称量化所有矩阵（第 30 章的做法），返回一份采样用的副本。"""
    q = copy.deepcopy(model)
    with torch.no_grad():
        for p in q.parameters():
            if p.dim() >= 2:
                top = 2 ** (bits - 1) - 1
                scale = p.abs().max() / top
                p.copy_((p / scale).round().clamp(-top, top) * scale)
    return q

@torch.no_grad()
def evaluate(model, bits=None):
    """每个首字采 8 个回答（固定随机数），看奖励和写出了多少种不同的第一句。bits：先量化成几位再采样。"""
    prompts = torch.tensor([[EOS, f] for f in FIRST] * 8)
    x, _ = sample(quantize(model, bits) if bits else model, prompts, torch.Generator().manual_seed(999))
    rows = [row[1:].tolist() for row in x]
    return sum(map(reward, rows)) / len(rows), len({first_line(r)[0] for r in rows}), len(rows)

r, distinct, n = evaluate(base)
print(f"{len(FIRST)} 个首字；基座的奖励 {r:.2f}，{n} 个回答里有 {distinct} 种不同的第一句")
```

```text
23 个首字；基座的奖励 0.02，184 个回答里有 184 种不同的第一句
```

::: v-pre
## 2. GRPO 与熵

每步 8 个首字 × 8 个回答，组内标准化优势，学习率 2e-3，训 100 步；每步还记下策略在这些位置上的平均熵。
采样端 `sampler` 默认就是策略本身（FP32），第 4 节再换成别的。
:::

<p class="nb-label">In [4]</p>

```python
def grpo(seed, sampler="FP32", tis=False, steps=100, groups=8, group_size=8, lr=2e-3, cap=2.0):
    policy = copy.deepcopy(base).train()
    opt = torch.optim.AdamW(policy.parameters(), lr=lr, weight_decay=0.0)
    gen = torch.Generator().manual_seed(seed)                # 种子决定抽哪些首字、采样出什么
    hist = []
    for step in range(steps):
        pick = torch.randint(0, len(FIRST), (groups,), generator=gen)
        prompts = torch.tensor([[EOS, FIRST[i]] for i in pick]).repeat_interleave(group_size, 0)
        policy.eval()
        if sampler.startswith("INT"):
            x, mu = sample(quantize(policy, int(sampler[3:])), prompts, gen)
        else:
            x, mu = sample(policy, prompts, gen, head_bf16=sampler == "输出层 BF16")
        policy.train()
        r = torch.tensor([reward(row[1:].tolist()) for row in x]).view(groups, group_size)
        adv = ((r - r.mean(1, keepdim=True)) / (r.std(1, keepdim=True) + 1e-4)).flatten()
        logp_all = head_logits(policy, x[:, :-1])[:, 1:].log_softmax(-1)   # 训练端（FP32）重新算一遍
        logp = logp_all.gather(2, x[:, 2:, None]).squeeze(2)
        weight = (logp.detach() - mu).exp().clamp(max=cap) if tis else 1.0   # 截断重要性采样
        loss = -(weight * adv[:, None] * logp).mean()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
        opt.step()
        hist.append({"reward": r.mean().item(),
                     "entropy": -(logp_all.exp() * logp_all).sum(-1).mean().item(),
                     "mismatch": (logp.detach() - mu).abs().mean().item()})
    return policy.eval(), hist

def fifths(values):
    k = len(values) // 5
    return " ".join(f"{sum(values[i * k:(i + 1) * k]) / k:5.2f}" for i in range(5))
```

<p class="nb-label">In [5]</p>

```python
runs = {}
t0 = time.time()
for seed in SEEDS:
    policy, hist = runs[seed] = grpo(seed)
    r, distinct, n = evaluate(policy)
    print(f"种子 {seed}  训练时的奖励（每 20 步平均）{fifths([h['reward'] for h in hist])}  │ "
          f"熵 {hist[0]['entropy']:.2f} → {hist[-1]['entropy']:.2f}  │ 评估：奖励 {r:.2f}，{n} 个回答 {distinct} 种第一句")
print(f"[计时，本机] 每次 GRPO 约 {(time.time() - t0) / 3:.1f} 秒")
policy = runs[0][0]
x, _ = sample(policy, torch.tensor([[EOS, f] for f in FIRST[:6]]), torch.Generator().manual_seed(1))
print("种子 0 训练后：" + " / ".join(first_line(row[1:].tolist())[0] for row in x))
log = {"entropy": {s: h for s, (_, h) in runs.items()}}
```

```text
种子 0  训练时的奖励（每 20 步平均） 0.07  0.58  0.97  0.99  0.99  │ 熵 4.92 → 1.40  │ 评估：奖励 1.00，184 个回答 24 种第一句
```

```text
种子 1  训练时的奖励（每 20 步平均） 0.12  0.41  0.94  1.00  0.99  │ 熵 5.03 → 0.04  │ 评估：奖励 1.00，184 个回答 27 种第一句
```

```text
种子 2  训练时的奖励（每 20 步平均） 0.01  0.07  0.82  0.99  0.99  │ 熵 4.97 → 0.03  │ 评估：奖励 1.00，184 个回答 24 种第一句
[计时，本机] 每次 GRPO 约 3.7 秒
种子 0 训练后：山年年年年 / 春年年年年 / 秋年年年年 / 风年年年年 / 云年年年年 / 月年年年年
```

::: v-pre
## 3. 同一组参数，采样端和训练端给出的概率不一样

把基座分别交给四种“推理引擎”采样：和训练端完全相同（FP32）、只有输出层用 BF16 算、全部矩阵 INT8、全部矩阵 INT4。
训练端始终用 FP32 重新算这些 token 的对数概率，量两边差多少。
:::

<p class="nb-label">In [6]</p>

```python
SAMPLERS = ("FP32", "输出层 BF16", "INT8", "INT4")
prompts = torch.tensor([[EOS, f] for f in FIRST] * 16)
mismatch = {}
for name in SAMPLERS:
    gen = torch.Generator().manual_seed(5)
    if name.startswith("INT"):
        x, mu = sample(quantize(base, int(name[3:])), prompts, gen)
    else:
        x, mu = sample(base, prompts, gen, head_bf16=name == "输出层 BF16")
    with torch.no_grad():
        logp = head_logits(base, x[:, :-1])[:, 1:].log_softmax(-1).gather(2, x[:, 2:, None]).squeeze(2)
    d = (logp - mu).flatten()
    mismatch[name] = d
    ratio = d.exp()
    print(f"{pad(name, 12)} 每个 token 的 |log π − log μ| 平均 {d.abs().mean():.4f}、最大 {d.abs().max():.3f}；"
          f"概率之比落在 [0.5, 2] 之外的 token {((ratio < 0.5) | (ratio > 2)).float().mean():.1%}")

print("整条回答的概率之比是每个 token 之比的连乘。按上面每个 token 的偏差随机抽样、加起来，看回答变长以后会怎样：")
gen = torch.Generator().manual_seed(0)
for name in SAMPLERS[1:]:
    d = mismatch[name]
    cells = []
    for length in (7, 1000, 10000):
        total = d[torch.randint(0, len(d), (2000, length), generator=gen)].sum(1)
        cells.append(f"{length:>5d} 个 token：{(total.abs() > math.log(2)).float().mean():5.0%}")
    print(f"{pad(name, 12)} 整条回答的概率之比超出 [0.5, 2] 的比例  " + "  ".join(cells))
```

```text
FP32         每个 token 的 |log π − log μ| 平均 0.0000、最大 0.000；概率之比落在 [0.5, 2] 之外的 token 0.0%
```

```text
输出层 BF16  每个 token 的 |log π − log μ| 平均 0.0040、最大 0.041；概率之比落在 [0.5, 2] 之外的 token 0.0%
INT8         每个 token 的 |log π − log μ| 平均 0.0219、最大 0.372；概率之比落在 [0.5, 2] 之外的 token 0.0%
```

```text
INT4         每个 token 的 |log π − log μ| 平均 0.2263、最大 3.584；概率之比落在 [0.5, 2] 之外的 token 4.7%
整条回答的概率之比是每个 token 之比的连乘。按上面每个 token 的偏差随机抽样、加起来，看回答变长以后会怎样：
输出层 BF16  整条回答的概率之比超出 [0.5, 2] 的比例      7 个 token：   0%   1000 个 token：   0%  10000 个 token：  46%
```

```text
INT8         整条回答的概率之比超出 [0.5, 2] 的比例      7 个 token：   0%   1000 个 token：  89%  10000 个 token： 100%
INT4         整条回答的概率之比超出 [0.5, 2] 的比例      7 个 token：  43%   1000 个 token： 100%  10000 个 token： 100%
```

::: v-pre
## 4. 用不一致的采样端训练，加不加 TIS

同样 3 个种子，采样端换成 INT8、INT4，训练端照常用 FP32；再各加一次截断重要性采样（TIS，上限 2）。
评估一律从 FP32 的策略采样。
:::

<p class="nb-label">In [7]</p>

```python
results = {"FP32（一致）": [evaluate(p)[0] for p, _ in runs.values()]}
for sampler in ("INT8", "INT4"):
    for tis in (False, True):
        name = f"{sampler}{' + TIS' if tis else ''}"
        trained_runs = [grpo(seed, sampler=sampler, tis=tis) for seed in SEEDS]
        results[name] = [evaluate(p)[0] for p, _ in trained_runs]
        on_sampler = [evaluate(p, bits=int(sampler[3:]))[0] for p, _ in trained_runs]
        log.setdefault("offpolicy", {})[name] = [h for _, h in trained_runs]
        print(f"{pad(name, 12)} 评估奖励：FP32 策略 " + " ".join(f"{v:.2f}" for v in results[name]) +
              "；采样端 " + " ".join(f"{v:.2f}" for v in on_sampler) +
              "；最后 20 步的训练奖励 " + " ".join(f"{sum(x['reward'] for x in h[-20:]) / 20:.2f}" for _, h in trained_runs))
print(f"{pad('FP32（一致）', 12)} 评估奖励：FP32 策略 " + " ".join(f"{v:.2f}" for v in results["FP32（一致）"]))
```

```text
INT8         评估奖励：FP32 策略 1.00 0.99 0.99；采样端 1.00 0.99 0.99；最后 20 步的训练奖励 1.00 0.99 0.99
```

```text
INT8 + TIS   评估奖励：FP32 策略 0.99 1.00 0.99；采样端 0.99 1.00 0.99；最后 20 步的训练奖励 1.00 1.00 0.99
```

```text
INT4         评估奖励：FP32 策略 0.99 1.00 1.00；采样端 0.98 1.00 1.00；最后 20 步的训练奖励 0.97 0.99 0.99
```

```text
INT4 + TIS   评估奖励：FP32 策略 1.00 1.00 0.00；采样端 1.00 1.00 0.21；最后 20 步的训练奖励 1.00 1.00 0.60
FP32（一致） 评估奖励：FP32 策略 1.00 1.00 1.00
```

<p class="nb-label">In [8]</p>

```python
with open("incidents_rl_log.json", "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False)
```

