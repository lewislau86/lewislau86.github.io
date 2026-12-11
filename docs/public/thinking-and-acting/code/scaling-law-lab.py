# 第 2.2 章（Kaplan 2020）与第 2.4 章（Chinchilla）的对照实验：同一批模型，两种读法
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/kaplan-scaling-laws
#           https://lewislau86.github.io/thinking-and-acting/chinchilla
#
# 依赖：torch、tokenizers（pip install torch tokenizers）。语料是 TinyLLM 的统一唐诗语料，
# 当前目录没有 tang-poems.jsonl 时会从网站下载一份（约 4 MB）并核对校验值。
#
#   python scaling-law-lab.py                    # 全部实验：5 个种子 × 两组训练，4 核 CPU 约 20 分钟
#   python scaling-law-lab.py --part kaplan      # 只跑第 2.2 章用到的“一条长调度”那一组
#   python scaling-law-lab.py --seeds 0          # 只跑一个种子，先试一下
#
# 每次训练的结果缓存在 .cache/scaling-law-lab.jsonl，中断后重跑会接着算；删掉缓存就从头算。
# 机器慢可以加 --max-seconds 分几次跑。种子只决定初始参数，所有训练读同一组预先抽好的 batch。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import json
import math
import time
from dataclasses import dataclass
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F
from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

parser = argparse.ArgumentParser()
parser.add_argument("--part", choices=["kaplan", "chinchilla", "all"], default="all")
parser.add_argument("--seeds", default="0,1,2,3,4", help="逗号分隔的种子，默认 0～4")
parser.add_argument("--cache", type=Path, default=Path(".cache/scaling-law-lab.jsonl"))
parser.add_argument("--max-seconds", type=float, default=None, help="本次最多训练这么多秒，没跑完就退出，下次接着算")
parser.add_argument("--threads", type=int, default=None, help="CPU 线程数，默认由 torch 决定")
parser.add_argument("--export", type=Path, default=None, help="把汇总结果另存为 JSON（配图用）")
args = parser.parse_args()
if args.threads:
    torch.set_num_threads(args.threads)
SEEDS = [int(s) for s in args.seeds.split(",")]
print("PyTorch", torch.__version__)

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

# ---------------------------------------------------------------------------
# 模型：与 TinyLLM 第 24 章的代理模型相同（词表 1024、2 层、RoPE、SwiGLU、输入输出共享权重），
# 宽度在第 24 章的 16～128 之外补了 8 和 12，让小预算下的最优点不落在网格边上。结构细节见 TinyLLM 第 6～11 章。

@dataclass
class TinyConfig:
    vocab_size: int = 1024
    d_model: int = 64
    n_layers: int = 2
    n_heads: int = 4
    context: int = 64
    rope_base: float = 10000.0


def rope_tables(context, head_dim, base):
    theta = base ** (-torch.arange(0, head_dim, 2).float() / head_dim)
    angle = torch.arange(context).float()[:, None] * theta
    return angle.cos(), angle.sin()


def apply_rope(x, cos, sin):
    T = x.shape[-2]
    cos, sin = cos[:T], sin[:T]
    x1, x2 = x[..., 0::2], x[..., 1::2]
    return torch.stack([x1 * cos - x2 * sin, x1 * sin + x2 * cos], dim=-1).flatten(-2)


class CausalSelfAttention(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.n_heads = cfg.n_heads
        self.qkv = nn.Linear(cfg.d_model, 3 * cfg.d_model, bias=False)
        self.proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)

    def forward(self, x, cos, sin):
        B, T, D = x.shape
        q, k, v = (t.view(B, T, self.n_heads, D // self.n_heads).transpose(1, 2)
                   for t in self.qkv(x).split(D, dim=-1))
        y = F.scaled_dot_product_attention(apply_rope(q, cos, sin), apply_rope(k, cos, sin), v, is_causal=True)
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
        self.norm1 = nn.RMSNorm(cfg.d_model)
        self.attn = CausalSelfAttention(cfg)
        self.norm2 = nn.RMSNorm(cfg.d_model)
        self.ffn = SwiGLU(cfg)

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
        nn.init.normal_(self.embed.weight, mean=0.0, std=cfg.d_model ** -0.5)
        with torch.no_grad():
            for b in self.blocks:
                b.attn.proj.weight.mul_((2 * cfg.n_layers) ** -0.5)
                b.ffn.down.weight.mul_((2 * cfg.n_layers) ** -0.5)

    def forward(self, idx, targets=None):
        x = self.embed(idx)
        for block in self.blocks:
            x = block(x, self.cos, self.sin)
        logits = self.norm(x) @ self.embed.weight.T                   # 输出层与词嵌入共享权重
        if targets is None:
            return logits
        return logits, F.cross_entropy(logits.view(-1, logits.size(-1)), targets.view(-1))


# region setup
WIDTHS = [8, 12, 16, 24, 32, 48, 64, 96, 128]
BATCH, CONTEXT, WARMUP = 16, 64, 10
TOKENS_PER_STEP = BATCH * CONTEXT
BUDGETS = [5e10 * 2 ** (k / 2) for k in range(7)]                     # 5e10 到 4e11，相邻两档差 √2 倍

def config_for(d):
    """宽度 32 及以上每个注意力头 16 维；更窄的模型只有一个头（与 TinyLLM 第 24 章的宽度 16、24 相同）。"""
    return TinyConfig(d_model=d, n_heads=max(1, d // 16))

def lr_for(d):
    """峰值学习率按 1/宽度 缩放（TinyLLM 第 24、25 章），宽度 64 时为 1e-2。"""
    return 1e-2 * 64 / d

PARAMS = {d: sum(p.numel() for p in TinyLLM(config_for(d)).parameters()) for d in WIDTHS}   # 全部参数，含词嵌入

def steps_for(d, C):
    """算力 C 下，宽度 d 能训练多少步：C = 6·N·D，D = 步数 × 每步 token 数。"""
    return round(C / (6 * PARAMS[d] * TOKENS_PER_STEP))
# endregion setup

# region data
poems = load_poems(17439)
first = poems[:6000]
tok_poems = [p["text"] for p in first if p["split"] == "train"]       # 分词器、验证集与 TinyLLM 第 17、23、24 章相同
val_poems = [p["text"] for p in first if p["split"] == "val"]
all_train = [p["text"] for p in poems if p["split"] == "train"]

tokenizer = Tokenizer(models.BPE())
tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
tokenizer.decoder = decoders.ByteLevel()
tokenizer.train_from_iterator(tok_poems, trainers.BpeTrainer(
    vocab_size=1024, special_tokens=["<pad>", "<unk>", "<bos>", "<eos>"],
    initial_alphabet=pre_tokenizers.ByteLevel.alphabet(), show_progress=False))
EOS = tokenizer.token_to_id("<eos>")

def to_stream(texts):
    ids = []
    for t in texts:
        ids += tokenizer.encode(t).ids + [EOS]
    return torch.tensor(ids)

train_ids, val_ids = to_stream(all_train), to_stream(val_poems)
MAX_STEPS = int(2.5 * len(train_ids) / TOKENS_PER_STEP)                # 一次训练最多把训练流读 2.5 遍，超过的组合不跑
HORIZON = 2 * MAX_STEPS                                               # 长调度的长度：所有读数都落在它的前一半
PLAN = torch.randint(0, len(train_ids) - CONTEXT - 1, (MAX_STEPS, BATCH), generator=torch.Generator().manual_seed(1234))

def runnable(d, C):
    return steps_for(d, C) <= MAX_STEPS

@torch.no_grad()
def evaluate(model):
    model.eval()
    n = (len(val_ids) - 1) // CONTEXT * CONTEXT
    xs, ys = val_ids[:n].view(-1, CONTEXT), val_ids[1:n + 1].view(-1, CONTEXT)
    total = sum(F.cross_entropy(model(xs[i:i + 64]).flatten(0, 1), ys[i:i + 64].flatten(), reduction="sum").item()
                for i in range(0, len(xs), 64))
    model.train()
    return total / ys.numel()                                         # 验证集上每 token 的 nats
# endregion data

print(f"训练流 {len(train_ids):,} 个 token；验证流 {len(val_ids):,} 个 token")
for d in WIDTHS:
    print(f"宽度 {d:3d}：N = {PARAMS[d]:7,}   各档预算的步数 " + " ".join(
        f"{steps_for(d, C):5d}" if runnable(d, C) else "    —" for C in BUDGETS))
print(f"— 表示要把训练流读 2.5 遍以上，不跑。长调度的长度 HORIZON = {HORIZON} 步")

# ---------------------------------------------------------------------------
# region train
def cosine_lr(peak, horizon):
    """warmup 10 步，然后在 horizon 步内按余弦从峰值降到峰值的 10%（Chinchilla 附录 D.1 的做法）。"""
    def lr(s):
        if s < WARMUP:
            return peak * (s + 1) / WARMUP
        t = min(1.0, (s - WARMUP) / max(1, horizon - WARMUP))
        return peak * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * t)))
    return lr

def train(d, seed, horizon, stop, readouts):
    """训练宽度 d：学习率按长度为 horizon 的余弦调度，走到第 stop 步为止；在 readouts 里的每一步测一次验证损失。
    两组训练只有 horizon 不同：长调度组所有宽度共用 HORIZON，匹配组让 horizon 等于这次实际训练的步数。"""
    torch.manual_seed(seed)                                           # 种子只决定初始参数
    model = TinyLLM(config_for(d))
    decay = [p for p in model.parameters() if p.dim() >= 2]
    no_decay = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": 0.1},
                             {"params": no_decay, "weight_decay": 0.0}], lr=lr_for(d))
    lr = cosine_lr(lr_for(d), horizon)
    curve = {}
    for step in range(stop):
        for group in opt.param_groups:
            group["lr"] = lr(step)
        idx = PLAN[step][:, None] + torch.arange(CONTEXT + 1)
        _, loss = model(train_ids[idx[:, :-1]], train_ids[idx[:, 1:]])
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if step + 1 in readouts:
            curve[step + 1] = evaluate(model)
    return curve
# endregion train

# 缓存：每次训练一行 JSON，键是“组别|宽度|种子|步数”。
cache = {}
if args.cache.exists():
    for line in args.cache.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        cache[row["key"]] = {int(k): v for k, v in row["curve"].items()}
args.cache.parent.mkdir(parents=True, exist_ok=True)
t_start = time.time()

def cached(key, fn):
    if key not in cache:
        if args.max_seconds and time.time() - t_start > args.max_seconds:
            raise SystemExit(f"已用完 --max-seconds，缓存了 {len(cache)} 次训练；再运行一次接着算")
        t0 = time.time()
        cache[key] = fn()
        with args.cache.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"key": key, "curve": cache[key]}) + "\n")
        print(f"  训练 {key}：{time.time() - t0:.1f} 秒")
    return cache[key]

# region kaplan-runs
# 第一组（Kaplan 的读法）：每个宽度只训练一次，所有宽度共用同一条长调度（长度 HORIZON），
# 训练途中在各个预算对应的步数读验证损失。读完最后一个预算就停：后面的步数不影响已经读到的数。
# 另外按对数间隔多读一些点，用来画学习曲线。
CURVE_STEPS = {round(1.25 ** k) for k in range(40) if 1.25 ** k <= MAX_STEPS}

def kaplan_run(d, seed):
    marks = {steps_for(d, C) for C in BUDGETS if runnable(d, C)}
    stop = max(marks)
    readouts = marks | {s for s in CURVE_STEPS if s <= stop}
    return cached(f"long{HORIZON}|{d}|{seed}|{stop}", lambda: train(d, seed, HORIZON, stop, readouts))
# endregion kaplan-runs

# region matched-runs
# 第二组（Chinchilla 的读法）：每个预算单独训练，余弦调度的长度正好等于这次训练的步数。
def matched_run(d, seed, C):
    steps = steps_for(d, C)
    return cached(f"matched|{d}|{seed}|{steps}", lambda: train(d, seed, steps, steps, {steps}))[steps]
# endregion matched-runs

# ---------------------------------------------------------------------------
# region fit-tools
def fit_parabola(points):
    """points 是 [(N, loss)]。在最低点左右各取两个点，拟合 loss = a·(ln N)² + b·ln N + c，返回最低点的 N 和损失。"""
    points = sorted(points)
    i = min(range(len(points)), key=lambda k: points[k][1])
    chosen = points[max(0, i - 2):i + 3]
    x = torch.tensor([math.log(n) for n, _ in chosen], dtype=torch.float64)
    y = torch.tensor([l for _, l in chosen], dtype=torch.float64)
    a, b, c = torch.linalg.lstsq(torch.stack([x * x, x, torch.ones_like(x)], 1), y[:, None]).solution[:, 0].tolist()
    best = -b / (2 * a)
    return math.exp(best), a * best * best + b * best + c

def power_fit(xs, ys):
    """对数坐标上拟合直线 ln y = k·ln x + b，返回斜率 k。"""
    x = torch.tensor([math.log(v) for v in xs], dtype=torch.float64)
    y = torch.tensor([math.log(v) for v in ys], dtype=torch.float64)
    return torch.linalg.lstsq(torch.stack([x, torch.ones_like(x)], 1), y[:, None]).solution[0, 0].item()

def mean(xs):
    return sum(xs) / len(xs)

def spread(xs):
    return f"{mean(xs):.2f}（{len(xs)} 个种子，{min(xs):.2f}～{max(xs):.2f}）" if len(xs) > 1 else f"{xs[0]:.2f}（单个种子）"
# endregion fit-tools

summary = {"widths": WIDTHS, "params": PARAMS, "budgets": BUDGETS, "horizon": HORIZON, "max_steps": MAX_STEPS,
           "seeds": SEEDS, "tokens_per_step": TOKENS_PER_STEP, "train_tokens": len(train_ids)}

# ===========================================================================
# 第 2.2 章：Kaplan 的读法
print("\n== 第一组：所有宽度共用一条长调度，途中读数 ==")
long_curves = {(d, s): kaplan_run(d, s) for s in SEEDS for d in WIDTHS}

def long_loss(d, C, seeds=SEEDS):
    """长调度在预算 C 处的读数（默认取种子平均）；这个组合没跑就返回 None。"""
    return mean([long_curves[(d, s)][steps_for(d, C)] for s in seeds]) if runnable(d, C) else None

# region sample-efficiency
# 学习曲线（种子平均）：横轴是读过的 token 数。到达同一个损失，大模型要读的 token 少多少？
def avg_curve(d):
    steps = sorted(set.intersection(*(set(long_curves[(d, s)]) for s in SEEDS)))
    return [(st, mean([long_curves[(d, s)][st] for s in SEEDS])) for st in steps]

def tokens_to_reach(curve, target):
    """在对数 token 上线性插值，返回第一次降到 target 时读过的 token 数；没降到就返回 None。"""
    for (s0, l0), (s1, l1) in zip(curve, curve[1:]):
        if l1 <= target < l0:
            t = (l0 - target) / (l0 - l1)
            return math.exp(math.log(s0) + t * (math.log(s1) - math.log(s0))) * TOKENS_PER_STEP
    return None

curves = {d: avg_curve(d) for d in WIDTHS}
TARGETS = [5.6, 5.2, 4.9]
print("到达验证损失 5.6 / 5.2 / 4.9 要读多少 token（种子平均；— 表示在本实验的步数内没到）：")
for d in WIDTHS:
    cells = [tokens_to_reach(curves[d], t) for t in TARGETS]
    print(f"  宽度 {d:3d}（N = {PARAMS[d]:7,}）：" + "   ".join(f"{c / 1e3:7,.0f}K" if c else "      —" for c in cells))
# endregion sample-efficiency

# region kaplan-frontier
# 每档算力里，各个宽度的读数先降后升；在最低点附近拟合抛物线，找出这一档的最优参数量。
def isoflop(loss_fn):
    """loss_fn(d, C) 给出某个宽度在某档算力下的损失。返回每档 (最优 N, 最低损失)。"""
    out = []
    for C in BUDGETS:
        pts = [(PARAMS[d], loss_fn(d, C)) for d in WIDTHS if loss_fn(d, C) is not None]
        out.append(fit_parabola(pts))
    return out

long_opt = isoflop(long_loss)
print("长调度读数（种子平均）：")
for C, (n, l) in zip(BUDGETS, long_opt):
    best = min((d for d in WIDTHS if runnable(d, C)), key=lambda d: long_loss(d, C))
    print(f"  C = {C:.2e}：读数最低的是宽度 {best:3d}；抛物线最低点 N = {n:7,.0f}，损失 {l:.3f}")
long_a = power_fit(BUDGETS, [n for n, _ in long_opt])
long_a_seeds = [power_fit(BUDGETS, [n for n, _ in isoflop(lambda d, C: long_loss(d, C, [s]))]) for s in SEEDS]
print(f"最优参数量 ∝ C^a：种子平均后拟合 a = {long_a:.2f}；逐个种子拟合 {spread(long_a_seeds)}")
# endregion kaplan-frontier

summary["long"] = {f"{d}|{s}": long_curves[(d, s)] for d, s in long_curves}
summary["long_optima"] = long_opt
summary["long_a"], summary["long_a_seeds"] = long_a, long_a_seeds

if args.part != "kaplan":
    # =======================================================================
    # 第 2.4 章：Chinchilla 的读法
    print("\n== 第二组：每个预算单独训练，余弦长度与训练步数相同 ==")
    matched = {(d, s, C): matched_run(d, s, C) for s in SEEDS for C in BUDGETS for d in WIDTHS if runnable(d, C)}

    def matched_loss(d, C, seeds=SEEDS):
        return mean([matched[(d, s, C)] for s in seeds]) if runnable(d, C) else None

    # region isoflop-compare
    matched_opt = isoflop(matched_loss)
    print("每档算力的最优参数量（种子平均后拟合抛物线）：")
    for C, (nl, _), (nm, _) in zip(BUDGETS, long_opt, matched_opt):
        print(f"  C = {C:.2e}：长调度读数 N = {nl:7,.0f}   匹配调度 N = {nm:7,.0f}   两者之比 {nl / nm:.2f}")
    matched_a = power_fit(BUDGETS, [n for n, _ in matched_opt])
    matched_a_seeds = [power_fit(BUDGETS, [n for n, _ in isoflop(lambda d, C: matched_loss(d, C, [s]))]) for s in SEEDS]
    print(f"最优参数量 ∝ C^a：长调度读数 a = {long_a:.2f}；逐个种子 {spread(long_a_seeds)}")
    print(f"                  匹配调度   a = {matched_a:.2f}；逐个种子 {spread(matched_a_seeds)}")
    # endregion isoflop-compare

    # region readout-bias
    # 长调度读数比“同样步数、调度匹配”的结果高多少？按读数时走完了长调度的几分之几分组。
    bias = [(steps_for(d, C) / HORIZON, long_loss(d, C) - matched_loss(d, C), d, C)
            for d in WIDTHS for C in BUDGETS if runnable(d, C)]
    for lo, hi in [(0, 0.02), (0.02, 0.1), (0.1, 0.25), (0.25, 0.51)]:
        g = [b for f, b, _, _ in bias if lo <= f < hi]
        if g:
            print(f"  读数时走完长调度的 {lo:.0%}～{min(hi, 0.5):.0%}：{len(g):2d} 个点，长调度读数平均高 {mean(g):+.3f}（{min(g):+.3f}～{max(g):+.3f}）")
    # endregion readout-bias

    # region approach3
    # Chinchilla 的第三种做法：直接拟合 L(N, D) = E + A/N^α + B/D^β。照论文附录 D.2：
    # 在 log 空间用 Huber 损失（δ = 1e-3），L-BFGS，从一组初始值里取最好的。少于 60 步的训练不参与。
    points = [(PARAMS[d], steps_for(d, C) * TOKENS_PER_STEP, matched_loss(d, C))
              for d in WIDTHS for C in BUDGETS if runnable(d, C) and steps_for(d, C) >= 60]
    N = torch.tensor([p[0] for p in points], dtype=torch.float64)
    D = torch.tensor([p[1] for p in points], dtype=torch.float64)
    L = torch.tensor([p[2] for p in points], dtype=torch.float64)
    DELTA = 1e-3

    def objective(th, pick, scale):
        a, b, e, al, be = th
        pred = torch.logsumexp(torch.stack([a - al * N[pick].log(), b - be * D[pick].log(), e.expand(len(pick))]), 0)
        r = pred - L[pick].log()
        huber = torch.where(r.abs() <= DELTA, 0.5 * r * r, DELTA * (r.abs() - 0.5 * DELTA))
        return huber.sum() * scale

    def lbfgs(start, pick, scale):
        """PyTorch 的 L-BFGS，默认停止条件：梯度或目标的变化小于固定阈值就停。"""
        th = torch.tensor(start, dtype=torch.float64, requires_grad=True)
        opt = torch.optim.LBFGS([th], max_iter=200, line_search_fn="strong_wolfe")
        def closure():
            opt.zero_grad()
            loss = objective(th, pick, scale)
            loss.backward()
            return loss
        opt.step(closure)
        return th.detach().tolist()

    ALL = torch.arange(len(points))
    grid = [[a, b, e, al, be] for a in (0.0, 5.0, 10.0) for b in (0.0, 5.0, 10.0) for e in (-1.0, 0.0, 1.0)
            for al in (0.0, 0.5, 1.0) for be in (0.0, 0.5, 1.0)]
    fits = [lbfgs(g, ALL, 1 / DELTA) for g in grid]
    best = min(fits, key=lambda th: objective(torch.tensor(th, dtype=torch.float64), ALL, 1).item())
    a, b, e, al, be = best
    law = {"E": math.exp(e), "A": math.exp(a), "B": math.exp(b), "alpha": al, "beta": be, "a": be / (al + be)}
    print(f"第三种做法：E = {law['E']:.2f}，α = {law['alpha']:.2f}，β = {law['beta']:.2f}，推出 a = β/(α+β) = {law['a']:.2f}"
          f"（{len(points)} 个点，每个点是 {len(SEEDS)} 个种子的平均）")
    # endregion approach3

    # region bootstrap
    # 区间该有多宽？有放回地重抽这些点 200 次，每次从上面的最优解出发重新拟合，看 a 的 10%～90% 分位。
    # 两种写法只差一个常数倍：Huber 损失在 δ = 1e-3 时数值很小，直接交给 L-BFGS，变化量一开始就低于
    # 它的停止阈值，走几步就停了；除以 δ 后数值正常，优化器才真正走到新数据的最优点。
    def bootstrap(scale):
        gen = torch.Generator().manual_seed(0)
        out = []
        for _ in range(200):
            pick = torch.randint(0, len(points), (len(points),), generator=gen)
            th = lbfgs(best, pick, scale)
            out.append(th[4] / (th[3] + th[4]))
        out.sort()
        return out[20], out[179]

    boot_raw, boot_scaled = bootstrap(1.0), bootstrap(1 / DELTA)
    print(f"自助法 80% 区间：Huber 原样求和 a ∈ [{boot_raw[0]:.3f}, {boot_raw[1]:.3f}]；"
          f"除以 δ 后 a ∈ [{boot_scaled[0]:.3f}, {boot_scaled[1]:.3f}]")
    # endregion bootstrap

    summary.update({"matched": {f"{d}|{s}|{k}": matched[(d, s, C)] for (d, s, C) in matched for k in [BUDGETS.index(C)]},
                    "matched_optima": matched_opt, "matched_a": matched_a, "matched_a_seeds": matched_a_seeds,
                    "readout_bias": bias, "approach3": law, "boot_raw": boot_raw, "boot_scaled": boot_scaled})

print(f"\n本次运行 {time.time() - t_start:.0f} 秒（不含已缓存的训练）")
if args.export:
    args.export.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"汇总已写入 {args.export}")
