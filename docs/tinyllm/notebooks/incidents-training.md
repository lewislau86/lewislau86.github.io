---
title: "附录 C：小模型复现（二）：训练过程（notebook 在线查看）"
search: false
editLink: false
prev: false
next: false
pageClass: tinyllm-course
---

<!-- 本页由 scripts/build-tinyllm-code.py 根据 notebook 自动生成，请勿手改。 -->

::: tip 这是 notebook 的只读预览
[返回教案](/tinyllm/incidents-training) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/incidents-training.ipynb) · <a href="/tinyllm/notebooks/incidents-training.ipynb" download>下载 .ipynb</a> · <a href="/tinyllm/code/incidents-training.py" download>下载 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyllm/notebooks/incidents-training.ipynb)

下面的代码和输出与 notebook 文件完全一致。想修改、运行，请用 Colab 打开或下载到本地。
:::

::: v-pre
# 附录 C：小模型复现（二）：训练过程

配套教案：https://lewislau86.github.io/tinyllm/incidents-training

从上到下运行即可（`python incidents-training.py`），CPU 上约一分半（训练 18 个小模型）。需要安装 PyTorch 和 `tokenizers`。
这个文件是本附录代码的唯一来源：教案中的代码片段由 `# region 名字` / `# endregion 名字`
标记的区域直接引用，notebook 也由它生成（scripts/build-tinyllm-code.py）。

附录 A 的事故里，有三件和训练过程本身有关：Adam 的 ε 什么时候不再可以忽略、嵌入要不要做 weight decay、
硬件悄悄算错一个数会怎样。本附录在第 17 章的代理模型上逐一做对照。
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

模型和数据与附录 B 相同：第 17 章的代理模型（词表 1024、宽度 64、2 层），WSD，峰值学习率 1e-2，240 步。
训练函数多了三个选项：Adam 的 `eps`、嵌入是否做 weight decay、在第 120 步注入一次错误；另外每一步记下损失、梯度范数和嵌入的长度。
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

@torch.no_grad()
def val_loss(model):
    return F.cross_entropy(model(val_x).flatten(0, 1), val_y.flatten()).item()
```

<p class="nb-label">In [3]</p>

```python
def pad(text, width):
    """按显示宽度补空格：汉字占两格。"""
    return text + " " * (width - sum(2 if ord(ch) > 0x2E80 else 1 for ch in text))

def flip_bit(t, index, bit):
    """把张量 t 第 index 个元素（float32）的第 bit 位翻转：0 是尾数最低位，23～30 是指数，31 是符号。"""
    word = t.view(-1)[index:index + 1].view(torch.int32)
    word ^= 1 << bit

def train(seed, eps=1e-8, embed_decay=True, inject=None, skip_nonfinite=False, at=120):
    torch.manual_seed(seed)                                  # 种子只决定初始参数
    model = TinyLLM(cfg)
    matrices = [p for n, p in model.named_parameters() if p.dim() >= 2 and n != "embed.weight"]
    opt = torch.optim.AdamW([{"params": matrices, "weight_decay": 0.1},
                             {"params": [model.embed.weight], "weight_decay": 0.1 if embed_decay else 0.0},
                             {"params": [p for p in model.parameters() if p.dim() < 2], "weight_decay": 0.0}],
                            lr=PEAK, eps=eps)
    target = model.blocks[0].ffn.down.weight                 # 注入错误的位置：第 1 层前馈输出投影里绝对值最大的那个数
    where = int(target.detach().abs().argmax())
    corrupt_output = lambda mod, inp, out: flip_bit(out.detach(), 12345, 30) if mod.armed else None
    model.blocks[0].ffn.armed = False
    model.blocks[0].ffn.register_forward_hook(corrupt_output)
    hist = {"loss": [], "grad_norm": [], "embed_norm": []}
    for step in range(STEPS):
        for group in opt.param_groups:
            group["lr"] = PEAK * wsd(step)
        if inject and step == at and inject[0] == "权重":    # 存储出错：权重里的一位翻转，之后一直错着
            with torch.no_grad():
                flip_bit(target, where, inject[1])
        model.blocks[0].ffn.armed = bool(inject) and step == at and inject[0] == "激活"   # 计算出错：只错这一次
        idx = starts[step][:, None] + torch.arange(T + 1)
        loss = F.cross_entropy(model(train_ids[idx[:, :-1]]).flatten(0, 1), train_ids[idx[:, 1:]].flatten())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        if inject and step == at and inject[0] == "梯度":     # 计算出错：梯度里的一位翻转
            flip_bit(target.grad, where, inject[1])
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0).item()
        if not (skip_nonfinite and not math.isfinite(norm)):  # 保护：梯度范数不是有限数，就跳过这一步
            opt.step()
        hist["loss"].append(loss.item())
        hist["grad_norm"].append(norm)
        hist["embed_norm"].append(model.embed.weight.detach().norm().item())
    return model.eval(), opt, hist

t0 = time.time()
base = {seed: train(seed) for seed in SEEDS}
print(f"[计时，本机] 一次训练约 {(time.time() - t0) / 3:.1f} 秒")
for seed, (model, _, _) in base.items():
    print(f"种子 {seed}：验证损失 {val_loss(model):.3f}")
log = {}
```

```text
[计时，本机] 一次训练约 5.5 秒
种子 0：验证损失 4.733
```

```text
种子 1：验证损失 4.757
种子 2：验证损失 4.754
```

::: v-pre
## 1. Adam 的 ε 什么时候不能忽略

Adam 的一步是 $m / (\sqrt{v} + \varepsilon)$。$\sqrt{v}$ 大约是这个参数梯度的典型大小。先看本模型里梯度有多大：
:::

<p class="nb-label">In [4]</p>

```python
def adam_scale(opt, group):
    """每个参数分量的 √v̂（偏差修正后），也就是 Adam 眼里这个分量“梯度的典型大小”。"""
    out = []
    for p in opt.param_groups[group]["params"]:
        state = opt.state[p]
        out.append((state["exp_avg_sq"] / (1 - 0.999 ** state["step"].item())).sqrt().flatten())
    return torch.cat(out)

_, opt0, _ = base[0]
for name, group in (("矩阵", 0), ("嵌入", 1)):
    s = adam_scale(opt0, group)
    q = torch.quantile(s, torch.tensor([0.01, 0.5, 0.99]))
    print(f"{name}的 √v̂：1% 分位 {q[0]:.1e}，中位数 {q[1]:.1e}，99% 分位 {q[2]:.1e}")

EPS = (1e-8, 1e-4, 1e-3)
eps_runs = {1e-8: {s: base[s] for s in SEEDS}}
for eps in EPS[1:]:
    eps_runs[eps] = {s: train(s, eps=eps) for s in SEEDS}
print("eps      验证损失（3 个种子）        平均   √v̂ < eps 的比例：矩阵  嵌入")
for eps, runs in eps_runs.items():
    vals = [val_loss(m) for m, _, _ in runs.values()]
    _, opt, _ = runs[0]
    below = [(adam_scale(opt, g) < eps).float().mean().item() for g in (0, 1)]
    print(f"{eps:<8g} " + " ".join(f"{v:.3f}" for v in vals) + f"   {sum(vals) / 3:.3f}            {below[0]:6.1%}  {below[1]:5.1%}")
log["eps"] = {str(e): [val_loss(m) for m, _, _ in r.values()] for e, r in eps_runs.items()}
```

```text
矩阵的 √v̂：1% 分位 1.1e-04，中位数 6.1e-04，99% 分位 5.2e-03
嵌入的 √v̂：1% 分位 1.4e-05，中位数 6.4e-04，99% 分位 2.8e-03
```

```text
eps      验证损失（3 个种子）        平均   √v̂ < eps 的比例：矩阵  嵌入
```

```text
1e-08    4.733 4.757 4.754   4.748              0.0%   0.0%
```

```text
0.0001   4.739 4.743 4.782   4.755              0.4%  13.6%
```

```text
0.001    4.797 4.833 4.815   4.815             61.2%  68.6%
```

::: v-pre
## 2. 嵌入要不要做 weight decay

本课第 12 章的写法是“二维的参数都衰减”，嵌入表也在其中。OLMo 2 改成了嵌入不衰减。同样 3 个种子，只改这一处：
:::

<p class="nb-label">In [5]</p>

```python
no_decay = {s: train(s, embed_decay=False) for s in SEEDS}
for name, runs in (("嵌入衰减（第 12 章）", base), ("嵌入不衰减（OLMo 2）", no_decay)):
    vals = [val_loss(m) for m, _, _ in runs.values()]
    emb = [h["embed_norm"][-1] for _, _, h in runs.values()]
    gn = [sum(h["grad_norm"][-40:]) / 40 for _, _, h in runs.values()]
    print(f"{name}：验证损失 " + " ".join(f"{v:.3f}" for v in vals) + f"（平均 {sum(vals) / 3:.3f}）；"
          f"嵌入表的长度 {base[0][2]['embed_norm'][0]:.1f} → {sum(emb) / 3:.1f}；最后 40 步平均梯度范数 {sum(gn) / 3:.2f}")
log["embed"] = {"decay": base[0][2]["embed_norm"], "no_decay": no_decay[0][2]["embed_norm"],
                "decay_grad": base[0][2]["grad_norm"], "no_decay_grad": no_decay[0][2]["grad_norm"]}
```

```text
嵌入衰减（第 12 章）：验证损失 4.733 4.757 4.754（平均 4.748）；嵌入表的长度 32.0 → 41.2；最后 40 步平均梯度范数 0.46
```

```text
嵌入不衰减（OLMo 2）：验证损失 4.731 4.746 4.745（平均 4.741）；嵌入表的长度 32.0 → 46.7；最后 40 步平均梯度范数 0.50
```

::: v-pre
## 3. 一位翻转：静默数据损坏

在第 120 步注入一次错误，五种情况：权重、梯度、一次前向的激活，分别翻转不同的位。种子 0，单个种子：这是演示“出了错会留下什么痕迹”，不是比较哪种更好。
:::

<p class="nb-label">In [6]</p>

```python
CASES = {"不注入": None, "权重 第 30 位": ("权重", 30), "权重 第 25 位": ("权重", 25), "权重 第 3 位": ("权重", 3),
         "梯度 第 30 位": ("梯度", 30), "激活 第 30 位": ("激活", 30)}
sdc = {}
for name, inject in CASES.items():
    sdc[name] = base[0] if inject is None else train(0, inject=inject)
for name, inject in [("权重 第 30 位 + 跳过非有限步", ("权重", 30)), ("激活 第 30 位 + 跳过非有限步", ("激活", 30))]:
    sdc[name] = train(0, inject=inject, skip_nonfinite=True)

def fmt(x):
    return f"{x:9.3f}" if math.isfinite(x) and abs(x) < 1e4 else f"{x:9.2g}"
print(pad("", 30) + "第119步损失 第120步损失 第121步损失 第120步梯度范数 最终验证")
for name, (model, _, h) in sdc.items():
    print(pad(name, 30) + fmt(h["loss"][119]) + "  " + fmt(h["loss"][120]) + "  " + fmt(h["loss"][121]) + "    " + fmt(h["grad_norm"][120]) + "      " + fmt(val_loss(model)))
log["sdc"] = {name: {"loss": h["loss"], "grad_norm": [x if math.isfinite(x) else None for x in h["grad_norm"]]} for name, (_, _, h) in sdc.items()}
```

```text
                              第119步损失 第120步损失 第121步损失 第120步梯度范数 最终验证
不注入                            5.138      5.095      5.034        0.385          4.733
```

```text
权重 第 30 位                     5.138      6.931        nan          nan            nan
权重 第 25 位                     5.138      5.097      5.037        0.397          4.733
```

```text
权重 第 3 位                      5.138      5.095      5.034        0.385          4.733
梯度 第 30 位                     5.138      5.095      5.048          inf          4.732
```

```text
激活 第 30 位                     5.138      5.095        nan          nan            nan
权重 第 30 位 + 跳过非有限步      5.138      6.931      6.931          nan          6.931
```

```text
激活 第 30 位 + 跳过非有限步      5.138      5.095      5.035          nan          4.738
```

<p class="nb-label">In [7]</p>

```python
with open("incidents_training_log.json", "w", encoding="utf-8") as f:
    json.dump(log, f, ensure_ascii=False)
```

