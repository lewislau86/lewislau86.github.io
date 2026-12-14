# 《思考与行动之间》专题三（激活函数）的实验
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/  专题三的 3.0 至 3.3 章
#
#   python activation-lab.py --part compare   # 第 3.3 章：12 种前馈层激活在唐诗小模型上的对照（另给 3.1、3.2 提供统计）
#   python activation-lab.py --part align     # 第 3.1 章：训练 4 倍步数，看 SwiGLU 的离群通道和门/值对齐怎样长出来
#   python activation-lab.py --part qwen      # 第 3.1、3.2 章：在 Qwen2.5-0.5B 上量离群值，试截断、FP8 和激活稀疏
#
# 依赖：torch；--part qwen 还需要 safetensors、tokenizers、huggingface_hub（与第 1.10 章的 kv-compression.py 相同），
# 第一次运行会下载 Qwen/Qwen2.5-0.5B（约 1 GB；也可以设环境变量 QWEN_DIR 指向放着 model.safetensors 和 tokenizer.json 的目录）。
# 语料是 TinyLLM 的统一唐诗语料，当前目录没有 tang-poems.jsonl 时会从网站下载一份并核对校验值。
#
# 小模型和第 2.1 章的 arch-lab.py 同一套数据、batch 顺序和训练配方（4 层、宽 128、600 步、AdamW、余弦）。
# 每次训练的结果缓存在 .cache/activation-lab/，中断后重跑会接着算；机器慢可以加 --max-seconds 分几次跑。
# 4 核 CPU 上 compare 约 1 小时，align 约 15 分钟，qwen 约 15 分钟。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import json
import math
import time
from dataclasses import dataclass, replace
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

parser = argparse.ArgumentParser()
parser.add_argument("--part", default="all", choices=["compare", "align", "qwen", "all"])
parser.add_argument("--seeds", default="0,1,2", help="逗号分隔的种子，默认 0,1,2")
parser.add_argument("--only", default=None, help="compare 只跑这些激活（逗号分隔），用来把训练分给几个进程")
parser.add_argument("--cache", type=Path, default=Path(".cache/activation-lab"))
parser.add_argument("--max-seconds", type=float, default=None, help="本次最多训练这么多秒，没跑完就退出，下次接着算")
parser.add_argument("--threads", type=int, default=4)
parser.add_argument("--export", type=Path, default=None, help="把汇总结果写进这个 JSON（按 part 合并）")
args = parser.parse_args()
torch.set_num_threads(args.threads)
SEEDS = [int(s) for s in args.seeds.split(",")]
want = lambda p: args.part in (p, "all")
EXPORT = {}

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

# region data
# 按字建词表：0 = <bos>（每首诗开头），1 = <unk>，其余是训练集里最常见的 2000 个字。与 arch-lab.py 相同。
poems = load_poems(17439)
train_txt = [p["text"] for p in poems if p["split"] == "train"]
val_txt = [p["text"] for p in poems if p["split"] == "val"]
counts = {}
for t in train_txt:
    for ch in t:
        counts[ch] = counts.get(ch, 0) + 1
chars = sorted(counts, key=lambda c: (-counts[c], c))[:2000]
stoi = {c: i + 2 for i, c in enumerate(chars)}
VOCAB = len(chars) + 2


def to_stream(texts):
    ids = []
    for t in texts:
        ids += [0] + [stoi.get(c, 1) for c in t]
    return torch.tensor(ids)


train_ids, val_ids = to_stream(train_txt), to_stream(val_txt)
BATCH, CONTEXT, STEPS = 32, 128, 600
PLAN = torch.randint(0, len(train_ids) - 1024 - 1, (4 * STEPS, BATCH), generator=torch.Generator().manual_seed(1234))


def batch(step):
    idx = PLAN[step % len(PLAN)][:, None] % (len(train_ids) - CONTEXT - 1) + torch.arange(CONTEXT + 1)
    return train_ids[idx[:, :-1]], train_ids[idx[:, 1:]]


VAL_X = val_ids[:(len(val_ids) - 1) // CONTEXT * CONTEXT].view(-1, CONTEXT)
VAL_Y = val_ids[1:(len(val_ids) - 1) // CONTEXT * CONTEXT + 1].view(-1, CONTEXT)


@torch.no_grad()
def evaluate(model, n=None):
    """验证集上每个 token 的平均损失（nats）；n 只取前 n 段（每段 128 字），用于激活稀疏的扫描。"""
    model.eval()
    xs, ys = (VAL_X, VAL_Y) if n is None else (VAL_X[:n], VAL_Y[:n])
    total = sum(F.cross_entropy(model(xs[i:i + 32]).flatten(0, 1), ys[i:i + 32].flatten(), reduction="sum").item()
                for i in range(0, len(xs), 32))
    model.train()
    return total / ys.numel()
# endregion data

if args.part != "qwen":
    print(f"PyTorch {torch.__version__}；词表 {VOCAB}；训练流 {len(train_ids):,} 字，验证流 {len(val_ids):,} 字")


# ---------------------------------------------------------------------------
# region acts
# 门控激活：前馈层有 W_gate、W_up、W_down 三个矩阵，输出 W_down · act(g, u)，g = W_gate·x，u = W_up·x。
def swiglu(g, u):                        # LLaMA、Qwen、DeepSeek……：SiLU(g)·u，SiLU(g) = g·σ(g)
    return F.silu(g) * u

def geglu(g, u):                         # Gemma：GELU 的 tanh 近似当门
    return F.gelu(g, approximate="tanh") * u

def reglu(g, u):                         # ReLU 当门：g ≤ 0 的位置输出恰好是 0
    return F.relu(g) * u

def drelu(g, u):                         # Turbo Sparse 的 dReLU：两个分支都过 ReLU
    return F.relu(g) * F.relu(u)

def swiglu_oai(g, u, alpha=1.702, limit=7.0):   # gpt-oss：门 ≤ 7、值截在 ±7，门用 x·σ(1.702x)，值再加 1
    g, u = g.clamp(max=limit), u.clamp(-limit, limit)
    return g * torch.sigmoid(alpha * g) * (u + 1)

def swiglu_v4(g, u, limit=10.0):         # DeepSeek-V4：门 ≤ 10、值截在 ±10，其余照常
    return F.silu(g.clamp(max=limit)) * u.clamp(-limit, limit)

def situ(g, u, b1=4.0, b2=25.0):         # Kimi K3 的 SiTU-GLU：用 β·tanh(·/β) 给门和值各加一个平滑上限
    return b1 * torch.tanh(g / b1) * torch.sigmoid(g) * b2 * torch.tanh(u / b2)

def powlu(g, u, m=3.0):                  # PowLU（蚂蚁 Ling）：g > 0 时门是 g^(m/(√g+1))·σ(g)，g ≤ 0 时就是 SiLU
    gp = g.clamp_min(1e-12)
    return torch.where(g > 0, gp ** (m / (gp.sqrt() + 1)) * torch.sigmoid(g), F.silu(g)) * u

# 不带门控：两个矩阵，输出 W_down · act(W_up·x)；为了参数量相同，隐藏层宽 512（门控是 344）。
def relu2(x, p=None):                    # Primer、Nemotron：ReLU 再平方
    return F.relu(x).square()

def gelu(x, p=None):                     # GPT-2、BERT
    return F.gelu(x)

def xielu(x, p):                         # Apertus 的 xIELU：正半轴 α_p·x² + x/2，负半轴 α_n·(eˣ−1−x) + x/2；α_p、α_n 每层可训练
    ap, an = F.softplus(p[0]), 0.5 + F.softplus(p[1])
    return torch.where(x > 0, ap * x * x + 0.5 * x, an * (torch.expm1(x.clamp(max=0)) - x) + 0.5 * x)

def polynorm(x, p):                      # PolyCom 的 PolyNorm：x、x²、x³ 各自按 RMS 归一化后加权求和，系数可训练
    n = lambda t: t * torch.rsqrt(t.pow(2).mean(-1, keepdim=True) + 1e-6)
    return p[0] * n(x ** 3) + p[1] * n(x ** 2) + p[2] * n(x) + p[3]

GATED = {"swiglu": swiglu, "geglu": geglu, "reglu": reglu, "drelu": drelu, "oai": swiglu_oai, "v4": swiglu_v4,
         "situ": situ, "powlu": powlu}
PLAIN = {"gelu": gelu, "relu2": relu2, "xielu": xielu, "polynorm": polynorm}
# endregion acts

NAMES = {"swiglu": "SwiGLU", "geglu": "GeGLU", "reglu": "ReGLU", "drelu": "dReLU", "oai": "SwiGLU（gpt-oss 截断）",
         "v4": "SwiGLU（V4 截断）", "situ": "SiTU-GLU", "powlu": "PowLU", "gelu": "GELU", "relu2": "ReLU²",
         "xielu": "xIELU", "polynorm": "PolyNorm"}


@dataclass
class Cfg:
    d: int = 128
    heads: int = 8
    layers: int = 4
    vocab: int = VOCAB
    act: str = "swiglu"


def rope(x):
    T, d = x.shape[-2], x.shape[-1]
    inv = 10000.0 ** (-torch.arange(0, d, 2, dtype=torch.float32) / d)
    ang = torch.arange(T, dtype=torch.float32)[:, None] * inv
    x1, x2 = x[..., 0::2], x[..., 1::2]
    return torch.stack([x1 * ang.cos() - x2 * ang.sin(), x1 * ang.sin() + x2 * ang.cos()], -1).flatten(-2)


class Attention(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.c = c
        self.qkv = nn.Linear(c.d, 3 * c.d, bias=False)
        self.out = nn.Linear(c.d, c.d, bias=False)

    def forward(self, x):
        B, T, _ = x.shape
        q, k, v = self.qkv(x).view(B, T, 3, self.c.heads, -1).permute(2, 0, 3, 1, 4)
        o = F.scaled_dot_product_attention(rope(q), rope(k), v, is_causal=True)
        return self.out(o.transpose(1, 2).reshape(B, T, -1))


# region ffn
class FFN(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.kind, self.gated = c.act, c.act in GATED
        h = 344 if self.gated else 512                       # 三个矩阵 × 344 ≈ 两个矩阵 × 512，参数量相同
        self.up = nn.Linear(c.d, h, bias=False)
        self.gate = nn.Linear(c.d, h, bias=False) if self.gated else None
        self.down = nn.Linear(h, c.d, bias=False)
        if c.act == "xielu":                                 # 原始参数，使 α_p = α_n = 0.8（论文的初值）
            self.p = nn.Parameter(torch.tensor([math.log(math.expm1(0.8)), math.log(math.expm1(0.3))]))
        elif c.act == "polynorm":                            # 三项系数初值 1/3，偏置 0
            self.p = nn.Parameter(torch.tensor([1 / 3, 1 / 3, 1 / 3, 0.0]))
        self.hook = None                                     # 分析时插进来：看或改 down 的输入

    def forward(self, x):
        if self.gated:
            h = GATED[self.kind](self.gate(x), self.up(x))
        else:
            h = PLAIN[self.kind](self.up(x), getattr(self, "p", None))
        if self.hook is not None:
            h = self.hook(self, h)
        return self.down(h)
# endregion ffn


class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.n1, self.n2 = nn.RMSNorm(c.d), nn.RMSNorm(c.d)
        self.attn, self.ffn = Attention(c), FFN(c)

    def forward(self, x):
        x = x + self.attn(self.n1(x))
        return x + self.ffn(self.n2(x))


class LM(nn.Module):
    def __init__(self, c: Cfg):
        super().__init__()
        self.c = c
        self.embed = nn.Embedding(c.vocab, c.d)
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.layers))
        self.norm = nn.RMSNorm(c.d)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, std=0.02)
        nn.init.normal_(self.embed.weight, std=0.02)
        with torch.no_grad():
            for b in self.blocks:
                b.attn.out.weight.mul_((2 * c.layers) ** -0.5)
                b.ffn.down.weight.mul_((2 * c.layers) ** -0.5)

    def forward(self, idx, resid=None):
        x = self.embed(idx)
        for b in self.blocks:
            x = b(x)
            if resid is not None:
                resid.append(x)
        return self.norm(x) @ self.embed.weight.T


def n_params(model):
    return sum(p.numel() for p in model.parameters())


# ---------------------------------------------------------------------------
# 缓存与断点（与 arch-lab.py 相同）
args.cache.mkdir(parents=True, exist_ok=True)
T0 = time.time()
CURRENT = {"key": None}


def resume(model, opt):
    part = args.cache / f"{CURRENT['key']}.part.pt" if CURRENT["key"] else None
    if part is None or not part.exists():
        return 0, []
    blob = torch.load(part, weights_only=False)
    model.load_state_dict(blob["model"])
    opt.load_state_dict(blob["opt"])
    return blob["step"], blob["curve"]


def pause(model, opt, step, curve):
    if CURRENT["key"] and args.max_seconds and step % 20 == 0 and time.time() - T0 > args.max_seconds:
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "step": step, "curve": curve},
                   args.cache / f"{CURRENT['key']}.part.pt")
        raise SystemExit(f"已用完 --max-seconds，{CURRENT['key']} 停在第 {step} 步；再运行一次接着算")


def train(c: Cfg, seed, steps=STEPS, lr=3e-3, warmup=50, every=None, probe=None):
    """AdamW（权重衰减 0.1），warmup 后余弦降到峰值的 10%；梯度裁剪 1.0。与 arch-lab.py 的配方相同。
    every、probe：每隔 every 步调用一次 probe(model)，结果记进 curve（第 3.1 章看离群值怎样随训练长出来）。"""
    torch.manual_seed(seed)                                  # 种子只决定初始参数
    model = LM(c)
    decay = [p for p in model.parameters() if p.dim() >= 2]
    other = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": 0.1}, {"params": other, "weight_decay": 0.0}],
                            lr=lr, betas=(0.9, 0.95))
    s0, curve = resume(model, opt)
    for s in range(s0, steps):
        pause(model, opt, s, curve)
        f = (s + 1) / warmup if s < warmup else 0.1 + 0.45 * (1 + math.cos(math.pi * (s - warmup) / max(1, steps - warmup)))
        for g in opt.param_groups:
            g["lr"] = lr * f
        x, y = batch(s)
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if every and (s + 1) % every == 0:
            curve.append({"step": s + 1, "loss": loss.item(), **probe(model)})
    return model, curve


def cached(key, build, fn):
    path = args.cache / f"{key}.pt"
    if path.exists():
        blob = torch.load(path, weights_only=False)
        model = build()
        model.load_state_dict(blob["state"])
        return model, blob["metrics"]
    if args.max_seconds and time.time() - T0 > args.max_seconds:
        raise SystemExit(f"已用完 --max-seconds；再运行一次接着算（缓存在 {args.cache}）")
    t = time.time()
    outer, CURRENT["key"] = CURRENT["key"], key
    model, metrics = fn()
    CURRENT["key"] = outer
    torch.save({"state": model.state_dict(), "metrics": metrics}, path)
    (args.cache / f"{key}.part.pt").unlink(missing_ok=True)
    print(f"  [训练] {key}：{time.time() - t:.0f} 秒", flush=True)
    return model, metrics


def run(act, seed):
    c = Cfg(act=act)

    def fn():
        model, _ = train(c, seed)
        return model, {"val": evaluate(model), "params": n_params(model)}
    return cached(f"{act}-s{seed}", lambda: LM(c), fn)


def mean(xs):
    return sum(xs) / len(xs)


def spread(xs, fmt="{:.3f}"):
    return (fmt + "（" + fmt + "～" + fmt + "）").format(mean(xs), min(xs), max(xs)) if len(xs) > 1 else fmt.format(xs[0])


def export(name, value):
    EXPORT[name] = value


# ---------------------------------------------------------------------------
# region stats
PROBE_X = VAL_X[:16]                                         # 固定的 16 段验证文本（2048 个字），统计激活用


@torch.no_grad()
def collect(model, x=PROBE_X):
    """跑一遍前向，收集每层前馈层 down 的输入 h（形状 token × 隐藏宽度）和每层输出的残差流。"""
    hs, resid = [], []
    for b in model.blocks:
        b.ffn.hook = lambda m, h: (hs.append(h.flatten(0, 1)), h)[1]
    model.eval()
    model(x, resid)
    model.train()
    for b in model.blocks:
        b.ffn.hook = None
    return hs, [r.flatten(0, 1) for r in resid]


def kurtosis(t):
    t = t.flatten().double()
    return (((t - t.mean()) ** 4).mean() / t.var(unbiased=False) ** 2).item()


@torch.no_grad()
def act_stats(model):
    """down 输入 h 的统计（各层取平均或最大）：恰好为 0 的比例、峰度、最大值是非零值中位数的多少倍；残差流的最大值/中位数。"""
    hs, resid = collect(model)
    a = [h.abs() for h in hs]
    return {
        "zero": mean([(h == 0).float().mean().item() for h in hs]),
        "kurt": mean([kurtosis(h) for h in hs]),
        "amax": max(x.max().item() for x in a),
        "ratio": max((x.max() / x[x > 0].median()).item() for x in a),     # 中位数只取非零的值（ReLU 系一大半是 0）
        "resid_ratio": max((r.abs().max() / r.abs().median()).item() for r in resid),
    }


@torch.no_grad()
def alignment(model):
    """每个隐藏通道 i 的门向量 W_gate[i] 和值向量 W_up[i] 的余弦（Fishman 等人说离群通道里两者会对齐）。
    返回：h 最大的那个通道的 |cos|、全部通道 |cos| 的中位数，以及两者的秩相关。"""
    hs, _ = collect(model)
    top, med, rho = [], [], []
    for b, h in zip(model.blocks, hs):
        cos = F.cosine_similarity(b.ffn.gate.weight, b.ffn.up.weight, dim=1).abs()
        amax = h.abs().max(0).values
        top.append(cos[amax.argmax()].item())
        med.append(cos.median().item())
        ra, rc = amax.argsort().argsort().float(), cos.argsort().argsort().float()
        rho.append(torch.corrcoef(torch.stack([ra, rc]))[0, 1].item())
    return {"top_cos": mean(top), "median_cos": mean(med), "rho": mean(rho)}


@torch.no_grad()
def pre_stats(model):
    """门控激活在“进激活之前”的门 g 和值 u：最大值，以及超过 7、10 的比例（gpt-oss、DeepSeek-V4 的截断线）。"""
    gs, us = [], []
    hooks = [b.ffn.gate.register_forward_hook(lambda m, i, o: gs.append(o)) for b in model.blocks]
    hooks += [b.ffn.up.register_forward_hook(lambda m, i, o: us.append(o)) for b in model.blocks]
    model.eval()
    model(PROBE_X)
    model.train()
    for h in hooks:
        h.remove()
    g, u = torch.cat([x.flatten() for x in gs]), torch.cat([x.flatten() for x in us]).abs()
    return {"gmax": g.max().item(), "umax": u.max().item(), "g7": (g > 7).float().mean().item(),
            "u7": (u > 7).float().mean().item(), "g10": (g > 10).float().mean().item(), "u10": (u > 10).float().mean().item()}
# endregion stats


# region sparsify
def keep_top(h, p):
    """每个 token 只留 |h| 最大的 (1−p) 部分，其余置零（TEAL 式按幅值阈值；这里按每个 token 的分位数取）。"""
    if p <= 0:
        return h
    k = max(1, round(h.shape[-1] * (1 - p)))
    thr = h.abs().topk(k, dim=-1).values[..., -1:]
    return torch.where(h.abs() >= thr, h, torch.zeros_like(h))


@torch.no_grad()
def sparsity_curve(model, ps=(0.5, 0.7, 0.9), n=64):
    """down 输入置零比例 p 时验证损失（前 n 段）；p 包含原本就是 0 的部分。"""
    out = {"0": evaluate(model, n)}
    for p in ps:
        for b in model.blocks:
            b.ffn.hook = lambda m, h, p=p: keep_top(h, p)
        out[str(p)] = evaluate(model, n)
    for b in model.blocks:
        b.ffn.hook = None
    return out


def union_fraction(active, B):
    """active：token × 隐藏宽度 的布尔矩阵。B 个相邻 token 一起算时，down 矩阵要读多少比例的行（各组取平均）。"""
    T = active.shape[0] // B * B
    return active[:T].view(-1, B, active.shape[1]).any(1).float().mean().item()
# endregion sparsify


@torch.no_grad()
def analyze(model):
    hs, _ = collect(model)
    res = {**act_stats(model), "curve": sparsity_curve(model)}
    if model.c.act in GATED:
        res.update(alignment(model))
        res.update(pre_stats(model))
    # 同时处理 B 个 token 时要读的行：自然的 0（ReLU 系）和按幅值留 30%（p = 0.7）两种口径
    res["union_natural"] = {B: mean([union_fraction(h != 0, B) for h in hs]) for B in (1, 4, 16, 64)}
    res["union_p70"] = {B: mean([union_fraction(keep_top(h, 0.7) != 0, B) for h in hs]) for B in (1, 4, 16, 64)}
    return res


ANALYSIS_VERSION = 3


def analysis(key, model):
    path = args.cache / f"{key}.analysis.json"
    if path.exists():
        blob = json.loads(path.read_text())
        if blob.get("v") == ANALYSIS_VERSION:
            return blob["res"]
    res = analyze(model)
    path.write_text(json.dumps({"v": ANALYSIS_VERSION, "res": res}))
    return res


# ===========================================================================
# 第 3.3 章（以及 3.1、3.2 的统计）：12 种激活
if want("compare"):
    print("\n== 12 种前馈层激活：4 层、宽 128、600 步，参数量对齐 ==")
    acts = list(GATED) + list(PLAIN)
    if args.only:
        acts = [a for a in acts if a in args.only.split(",")]
    rows = {}
    for act in acts:
        runs = [run(act, s) for s in SEEDS]
        an = [analysis(f"{act}-s{s}", m) for s, (m, _) in zip(SEEDS, runs)]
        rows[act] = {"val": [r[1]["val"] for r in runs], "params": runs[0][1]["params"], "an": an}
    if not args.only:
        base = mean(rows["swiglu"]["val"])
        print(f"{'激活':22s}{'参数':>11s}  {'验证损失（3 个种子）':22s}{'比 SwiGLU':>9s}  {'恰为 0':>7s}{'峰度':>8s}{'最大/中位':>10s}")
        for act, r in rows.items():
            a = r["an"]
            print(f"{NAMES[act]:22s}{r['params']:>11,}  {spread(r['val']):22s}{mean(r['val']) - base:>+9.3f}  "
                  f"{mean([x['zero'] for x in a]):>7.1%}{mean([x['kurt'] for x in a]):>8.1f}{mean([x['ratio'] for x in a]):>10.0f}")
        # region compare-sparsity
        print("\n按幅值把 down 的输入置零（每个 token 只留最大的一部分），验证损失（前 64 段，3 个种子平均）：")
        print(f"{'激活':22s}{'不置零':>8s}{'置零 50%':>9s}{'置零 70%':>9s}{'置零 90%':>9s}")
        for act in ["swiglu", "geglu", "reglu", "drelu", "relu2", "gelu", "xielu"]:
            cv = [x["curve"] for x in rows[act]["an"]]
            print(f"{NAMES[act]:22s}" + "".join(f"{mean([c[k] for c in cv]):>9.3f}" for k in ("0", "0.5", "0.7", "0.9")))
        print("\n同时处理 B 个相邻 token 时，down 矩阵要读的行的比例（3 个种子平均）：")
        print(f"{'激活 / 口径':30s}" + "".join(f"{'B=' + str(B):>8s}" for B in (1, 4, 16, 64)))
        for act, kind, label in [("relu2", "union_natural", "ReLU²：自然的 0"), ("drelu", "union_natural", "dReLU：自然的 0"),
                                 ("reglu", "union_natural", "ReGLU：自然的 0"), ("swiglu", "union_p70", "SwiGLU：按幅值留 30%"),
                                 ("relu2", "union_p70", "ReLU²：按幅值留 30%")]:
            u = [x[kind] for x in rows[act]["an"]]
            print(f"{label:30s}" + "".join(f"{mean([x[str(B)] if str(B) in x else x[B] for x in u]):>8.1%}" for B in (1, 4, 16, 64)))
        # endregion compare-sparsity
        print("\n门控激活：h 最大的通道里，门向量和值向量的 |余弦|（3 个种子平均）")
        for act in ["swiglu", "geglu", "situ", "powlu"]:
            a = rows[act]["an"]
            print(f"{NAMES[act]:22s}最大通道 {mean([x['top_cos'] for x in a]):.3f}   全部通道中位数 {mean([x['median_cos'] for x in a]):.3f}   "
                  f"秩相关 {mean([x['rho'] for x in a]):+.2f}")
        print("\n门控激活在进激活之前：门 g 的最大值、|值 u| 的最大值，以及超过 7、10 的比例（3 个种子平均）")
        for act in ["swiglu", "oai", "v4", "situ"]:
            a = rows[act]["an"]
            print(f"{NAMES[act]:22s}g 最大 {mean([x['gmax'] for x in a]):5.1f}  |u| 最大 {mean([x['umax'] for x in a]):5.1f}  "
                  f"g>7 {mean([x['g7'] for x in a]):.4%}  |u|>7 {mean([x['u7'] for x in a]):.4%}  "
                  f"g>10 {mean([x['g10'] for x in a]):.4%}  |u|>10 {mean([x['u10'] for x in a]):.4%}")
        export("compare", {k: {"val": v["val"], "params": v["params"], "an": v["an"]} for k, v in rows.items()})


# ===========================================================================
# 第 3.1 章：训练更久，离群值是不是越来越大
if want("align"):
    print("\n== 训练 2400 步（4 倍），每 200 步看一次 down 输入的最大值和门/值对齐 ==")
    LONG = 4 * STEPS

    def probe(model):
        s = act_stats(model)
        out = {"amax": s["amax"], "ratio": s["ratio"], "kurt": s["kurt"]}
        if model.c.act in GATED:
            out.update(alignment(model))
        return out

    traj = {}
    for act in [a for a in ["swiglu", "situ", "relu2"] if not args.only or a in args.only.split(",")]:
        c = Cfg(act=act)

        def fn(c=c):
            model, curve = train(c, 0, steps=LONG, every=200, probe=probe)
            return model, {"val": evaluate(model), "curve": curve}
        traj[act] = cached(f"long-{act}-s0", lambda c=c: LM(c), fn)[1]
    # region align-print
    print(f"{'激活':10s}{'步数':>6s}{'训练损失':>9s}{'h 最大':>9s}{'最大/中位':>10s}{'峰度':>8s}{'最大通道 |cos|':>15s}{'中位 |cos|':>11s}")
    for act, t in traj.items():
        for r in t["curve"]:
            if r["step"] in (200, 600, 1200, 1800, 2400):
                cos = f"{r['top_cos']:>15.3f}{r['median_cos']:>11.3f}" if "top_cos" in r else ""
                print(f"{NAMES[act]:10s}{r['step']:>6d}{r['loss']:>9.3f}{r['amax']:>9.2f}{r['ratio']:>10.0f}{r['kurt']:>8.1f}{cos}")
        print(f"{NAMES[act]:10s}验证损失 {t['val']:.3f}（600 步时见 compare）")
    # endregion align-print
    export("align", traj)


# ===========================================================================
# 第 3.1、3.2 章：Qwen2.5-0.5B
if want("qwen"):
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file
    from tokenizers import Tokenizer

    # region qwen
    # Qwen2.5-0.5B：24 层，宽 896，前馈层是 SwiGLU，隐藏宽 4864。照它的结构自己写前向，方便在 down 的输入上动手脚。
    def fetch(name):
        local = os.environ.get("QWEN_DIR")
        return os.path.join(local, name) if local else hf_hub_download("Qwen/Qwen2.5-0.5B", name)

    W = {k: v.float() for k, v in load_file(fetch("model.safetensors")).items()}
    tok = Tokenizer.from_file(fetch("tokenizer.json"))
    L, H, HKV, HD, D = 24, 14, 2, 64, 896

    def rms(x, w):
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + 1e-6) * w

    def rotary(x, pos):
        inv = 1.0 / 1e6 ** (torch.arange(0, HD, 2).float() / HD)
        ang = pos.float()[:, None] * inv
        cos, sin = torch.cat([ang.cos()] * 2, -1), torch.cat([ang.sin()] * 2, -1)
        return x * cos + torch.cat([-x[..., HD // 2:], x[..., :HD // 2]], -1) * sin

    @torch.no_grad()
    def qwen(ids, act=swiglu, hook=None, probe=None, layer_act=None):
        """返回每个位置预测下一个 token 的交叉熵。act(g, u) 换前馈层的激活（layer_act(l, g, u) 可以逐层不同）；hook(l, h) 改第 l 层 down 的输入；
        probe 是列表时，按层收集 (g, u, h, 残差流)。"""
        T = ids.shape[0]
        x = W["model.embed_tokens.weight"][ids]
        pos = torch.arange(T)
        for l in range(L):
            p = f"model.layers.{l}."
            h = rms(x, W[p + "input_layernorm.weight"])
            proj = lambda n: h @ W[p + f"self_attn.{n}_proj.weight"].T + W[p + f"self_attn.{n}_proj.bias"]
            q = rotary(proj("q").view(T, H, HD).transpose(0, 1), pos)
            k = rotary(proj("k").view(T, HKV, HD).transpose(0, 1), pos).repeat_interleave(H // HKV, 0)
            v = proj("v").view(T, HKV, HD).transpose(0, 1).repeat_interleave(H // HKV, 0)
            o = F.scaled_dot_product_attention(q, k, v, is_causal=True).transpose(0, 1).reshape(T, D)
            x = x + o @ W[p + "self_attn.o_proj.weight"].T
            h2 = rms(x, W[p + "post_attention_layernorm.weight"])
            g, u = h2 @ W[p + "mlp.gate_proj.weight"].T, h2 @ W[p + "mlp.up_proj.weight"].T
            m = layer_act(l, g, u) if layer_act is not None else act(g, u)
            if hook is not None:
                m = hook(l, m)
            x = x + m @ W[p + "mlp.down_proj.weight"].T
            if probe is not None:
                probe.append((g, u, m, x))
        logits = rms(x, W["model.norm.weight"]) @ W["model.embed_tokens.weight"].T
        return F.cross_entropy(logits[:-1], ids[1:], reduction="none")
    # endregion qwen

    # 评测文本：验证集的唐诗，接成 8 段、每段 256 个 token
    text = "\n".join(p for p in val_txt if len(p) >= 40)
    all_ids = torch.tensor(tok.encode(text).ids)
    SEQS = [all_ids[i * 256:(i + 1) * 256] for i in range(8)]
    qcache_path = args.cache / "qwen.json"
    QC = json.loads(qcache_path.read_text()) if qcache_path.exists() else {}

    def ppl(name, **kw):
        if name not in QC:
            if args.max_seconds and time.time() - T0 > args.max_seconds:
                raise SystemExit("已用完 --max-seconds；再运行一次接着算")
            nll = torch.cat([qwen(s, **kw) for s in SEQS])
            QC[name] = math.exp(nll.mean().item())
            qcache_path.write_text(json.dumps(QC))
        return QC[name]

    print(f"\n== Qwen2.5-0.5B：{len(SEQS)} 段验证集唐诗，每段 256 个 token ==")
    base = ppl("base")
    print(f"原样：困惑度 {base:.3f}")

    # region qwen-outliers
    # 每层 down 输入 h 的最大值、中位数，最大值落在第几个 token；门 g 和值 u 超过 7、10 的比例
    if "layers" not in QC:
        stats = []
        for si, s in enumerate(SEQS):
            pr = []
            qwen(s, probe=pr)
            for l, (g, u, m, x) in enumerate(pr):
                a = m.abs()
                i = a.max(1).values.argmax().item()
                stats.append({"seq": si, "layer": l, "amax": a.max().item(), "median": a.median().item(), "pos": i,
                              "tok": tok.decode([s[i].item()]), "chan": a[i].argmax().item(),
                              "g7": (g > 7).float().mean().item(), "u7": (u.abs() > 7).float().mean().item(),
                              "g10": (g > 10).float().mean().item(), "u10": (u.abs() > 10).float().mean().item(),
                              "gmax": g.max().item(), "umax": u.abs().max().item(),
                              "resid": x.abs().max().item(), "resid_med": x.abs().median().item()})
        QC["layers"] = stats
        qcache_path.write_text(json.dumps(QC))
    stats = QC["layers"]
    print("\n各层 down 输入的最大值（8 段里取最大）、最大/中位数，以及门 g、值 u 的最大值：")
    print(f"{'层':>3s}{'h 最大':>10s}{'最大/中位':>11s}{'位置':>6s}{'门 g 最大':>10s}{'|值 u| 最大':>11s}{'残差流最大':>11s}")
    for l in range(L):
        rows = [r for r in stats if r["layer"] == l]
        top = max(rows, key=lambda r: r["amax"])
        print(f"{l:>3d}{top['amax']:>10.1f}{top['amax'] / top['median']:>11.0f}{top['pos']:>6d}"
              f"{max(r['gmax'] for r in rows):>10.1f}{max(r['umax'] for r in rows):>11.1f}{max(r['resid'] for r in rows):>11.0f}")
    frac = lambda k: mean([r[k] for r in stats])
    print(f"全部层平均：门 g > 7 的比例 {frac('g7'):.4%}，|值 u| > 7 的比例 {frac('u7'):.4%}；"
          f"g > 10：{frac('g10'):.4%}，|u| > 10：{frac('u10'):.4%}")
    # endregion qwen-outliers

    # region qwen-clamp
    # 不重新训练，直接给 Qwen 的 SwiGLU 加上 gpt-oss / DeepSeek-V4 的截断，或者换成 SiTU 的平滑上限
    print("\n推理时直接改激活（不重新训练）：")
    for name, act in [("截断 7（只截，不改门的形状）", lambda g, u: swiglu_v4(g, u, 7.0)), ("截断 10（DeepSeek-V4）", swiglu_v4),
                      ("SiTU 平滑上限（4 / 25）", situ), ("截断 30", lambda g, u: swiglu_v4(g, u, 30.0))]:
        print(f"  {name:28s}困惑度 {ppl('act:' + name, act=act):.3f}")
    # 截在 10 时被截掉的值大多在哪一层？分开截，看困惑度的上升来自哪里
    print(f"  {'截断 10，只截最后一层':24s}困惑度 {ppl('layer:only23', layer_act=lambda l, g, u: swiglu_v4(g, u) if l == L - 1 else swiglu(g, u)):.3f}")
    print(f"  {'截断 10，最后一层不截':24s}困惑度 {ppl('layer:not23', layer_act=lambda l, g, u: swiglu(g, u) if l == L - 1 else swiglu_v4(g, u)):.3f}")
    print(f"  {'截断 10，只截第 2、3、21 层':22s}困惑度 {ppl('layer:spikes', layer_act=lambda l, g, u: swiglu_v4(g, u) if l in (2, 3, 21) else swiglu(g, u)):.3f}")
    share = {}
    for k in ("g10", "u10"):
        tot = sum(r[k] for r in stats)
        share[k] = sum(r[k] for r in stats if r["layer"] == L - 1) / tot
    print(f"  超过 10 的值里，最后一层（第 {L - 1} 层）占：门 g {share['g10']:.0%}，值 u {share['u10']:.0%}")
    # endregion qwen-clamp

    # region qwen-fp8
    # 把 down 的输入按 FP8（E4M3，最大 448）量化再还原：整个张量一个缩放、每个 token 一个缩放、先按通道缩放再整张量量化
    E4M3 = 448.0

    def fp8(t, scale):
        return (t / scale).clamp(-E4M3, E4M3).to(torch.float8_e4m3fn).float() * scale

    def per_tensor(l, h):
        return fp8(h, h.abs().max() / E4M3)

    def per_token(l, h):
        return fp8(h, h.abs().amax(1, keepdim=True).clamp_min(1e-12) / E4M3)

    def smooth(l, h):                                 # Smooth-SwiGLU 的思路：每个通道先除以自己的最大值，量化后再乘回去
        s = h.abs().amax(0, keepdim=True).clamp_min(1e-12)
        return fp8(h / s, 1.0 / E4M3) * s

    print("\ndown 输入按 FP8（E4M3）量化：")
    for name, hk in [("整张量一个缩放", per_tensor), ("每个 token 一个缩放", per_token), ("每个通道先缩放", smooth)]:
        print(f"  {name:16s}困惑度 {ppl('fp8:' + name, hook=hk):.3f}")
    # endregion qwen-fp8

    # region qwen-sparsity
    print("\n按幅值把 down 的输入置零（TEAL 式），以及按门的大小置零（CATS 式）：")
    print(f"{'置零比例':>8s}{'按 |h|':>10s}{'按 |SiLU(g)|':>14s}")
    for p in (0.25, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        teal = ppl(f"teal:{p}", hook=lambda l, h, p=p: keep_top(h, p))

        def cats_act(g, u, p=p):                       # 只看门：|SiLU(g)| 小的位置整个置零，不管值 u 有多大
            sg = F.silu(g)
            return keep_top(sg, p) * u
        cats = ppl(f"cats:{p}", act=cats_act) if p in (0.25, 0.5, 0.7) else None
        print(f"{p:>8.0%}{teal:>10.3f}" + (f"{cats:>14.3f}" if cats else ""))
    if "union" not in QC:
        pr = []
        qwen(SEQS[0], probe=pr)
        QC["union"] = {str(B): mean([union_fraction(keep_top(m, 0.5) != 0, B) for _, _, m, _ in pr]) for B in (1, 2, 4, 8, 16, 32, 64)}
        qcache_path.write_text(json.dumps(QC))
    print("每个 token 置零 50% 时，B 个相邻 token 一起算，down 要读的行：" +
          "，".join(f"B={B} {v:.1%}" for B, v in QC["union"].items()))
    # endregion qwen-sparsity
    export("qwen", QC)


if args.export:
    old = json.loads(args.export.read_text(encoding="utf-8")) if args.export.exists() else {}
    old.update(EXPORT)
    args.export.parent.mkdir(parents=True, exist_ok=True)
    args.export.write_text(json.dumps(old, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", args.export)
