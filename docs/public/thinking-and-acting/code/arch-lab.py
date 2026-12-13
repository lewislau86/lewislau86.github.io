# 《思考与行动之间》专题二（模型架构）的对照实验
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/  专题二的 2.0 至 2.5 章
#
# 依赖：torch（pip install torch）；--part io 还需要 tokenizers。语料是 TinyLLM 的统一唐诗语料，
# 当前目录没有 tang-poems.jsonl 时会从网站下载一份并核对校验值。按字建词表（训练集里最常见的 2000 个字）。
#
#   python arch-lab.py --part history    # 第 2.0 章：LSTM、2017 原版 Transformer、GPT-2、LLaMA 配方
#   python arch-lab.py --part block      # 第 2.1 章：Post-LN / Pre-LN / Peri-LN、SwiGLU 与 GELU、并行块
#   python arch-lab.py --part residual   # 第 2.2 章：超连接（HC）、流形约束超连接（mHC）、注意力残差、DenseFormer
#   python arch-lab.py --part moe        # 第 2.3 章：粗粒度与细粒度专家、共享专家、三种负载均衡
#   python arch-lab.py --part io         # 第 2.4 章：多 token 预测、掩码扩散、按字与 BPE
#
# 和第 1.4–1.9 章的 attention-lab.py 用同一套数据、batch 顺序和训练配方（600 步、AdamW、余弦），
# 每次训练的结果缓存在 .cache/arch-lab/，中断后重跑会接着算；机器慢可以加 --max-seconds 分几次跑。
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
parser.add_argument("--part", default="all", choices=["history", "block", "residual", "moe", "io", "all"])
parser.add_argument("--seeds", default="0,1", help="逗号分隔的种子，默认 0,1")
parser.add_argument("--cache", type=Path, default=Path(".cache/arch-lab"))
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
# 按字建词表：0 = <bos>（每首诗开头），1 = <unk>，其余是训练集里最常见的 2000 个字。与 attention-lab.py 相同。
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
PUNCT = torch.tensor([stoi.get(c, 1) for c in "，。"])

def to_stream(texts, enc=None):
    ids = []
    for t in texts:
        ids += [0] + (enc(t) if enc else [stoi.get(c, 1) for c in t])
    return torch.tensor(ids)

train_ids, val_ids = to_stream(train_txt), to_stream(val_txt)
VAL_CHARS = len(val_ids)                                       # 验证集的字数（含每首诗开头的 <bos>），BPC 的分母
BATCH, CONTEXT, STEPS = 32, 128, 600
PLAN = torch.randint(0, len(train_ids) - 1024 - 1, (4 * STEPS, BATCH), generator=torch.Generator().manual_seed(1234))

def batch(step, ids=None, context=CONTEXT):
    ids = train_ids if ids is None else ids
    idx = PLAN[step % len(PLAN)][:, None] % (len(ids) - context - 1) + torch.arange(context + 1)
    return ids[idx[:, :-1]], ids[idx[:, 1:]]

@torch.no_grad()
def evaluate(model, ids=None, context=CONTEXT):
    """验证集上的总损失（nats），返回 (每个 token 的平均损失, 每个字的比特数 BPC)。按 context 长度不重叠切块。"""
    ids = val_ids if ids is None else ids
    model.eval()
    n = (len(ids) - 1) // context * context
    xs, ys = ids[:n].view(-1, context), ids[1:n + 1].view(-1, context)
    total = sum(F.cross_entropy(model(xs[i:i + 32]).flatten(0, 1), ys[i:i + 32].flatten(), reduction="sum").item()
                for i in range(0, len(xs), 32))
    model.train()
    chars_covered = VAL_CHARS * n / (len(ids) - 1)               # 切块丢掉的尾巴按比例扣掉
    return total / ys.numel(), total / math.log(2) / chars_covered
# endregion data

print(f"PyTorch {torch.__version__}；词表 {VOCAB}；训练流 {len(train_ids):,} 字，验证流 {len(val_ids):,} 字")


# ---------------------------------------------------------------------------
# region config
@dataclass
class Cfg:
    d: int = 128
    heads: int = 8
    layers: int = 4
    vocab: int = VOCAB
    norm: str = "pre"            # pre：x + f(N(x))；post：N(x + f(x))（2017 原版）；peri：x + N(f(N(x)))（Gemma 2/3 的“三明治”）
    norm_type: str = "rms"       # rms 或 ln（LayerNorm）
    ffn: str = "swiglu"          # swiglu（三个矩阵）或 gelu / relu（两个矩阵）
    hidden: int = 344            # SwiGLU 用 344；两个矩阵的 FFN 用 512，参数量相同
    pos: str = "rope"            # rope / sinusoidal（2017 原版）/ learned（GPT-2）
    parallel: bool = False       # 注意力和前馈层并行（GPT-J、PaLM）
    residual: str = "plain"      # plain / hc（超连接）/ mhc（流形约束超连接）/ attnres（注意力残差）/ dense（DenseFormer）
    streams: int = 4             # hc、mhc 的残差流条数 n
    experts: int = 0             # >0 时前馈层换成 MoE：专家个数（不含共享专家）
    topk: int = 1
    shared: int = 0              # 共享专家个数
    balance: str = "aux"         # aux（Switch 式辅助损失）/ bias（DeepSeek-V3 式偏置）/ none
    mtp: float = 0.0             # >0：DeepSeek-V3 式的第 2 个 token 预测模块，损失权重 λ
    causal: bool = True          # False：双向注意力（掩码扩散模型）
    lstm: bool = False           # True：换成多层 LSTM（第 2.0 章的对照）
# endregion config


def make_norm(c):
    return nn.RMSNorm(c.d) if c.norm_type == "rms" else nn.LayerNorm(c.d)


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
        if self.c.pos == "rope":
            q, k = rope(q), rope(k)
        o = F.scaled_dot_product_attention(q, k, v, is_causal=self.c.causal)
        return self.out(o.transpose(1, 2).reshape(B, T, -1))


class FFN(nn.Module):
    def __init__(self, c, hidden=None):
        super().__init__()
        h = hidden or c.hidden
        self.kind = c.ffn
        self.up = nn.Linear(c.d, h, bias=False)
        self.gate = nn.Linear(c.d, h, bias=False) if c.ffn == "swiglu" else None
        self.down = nn.Linear(h, c.d, bias=False)

    def forward(self, x):
        if self.kind == "swiglu":
            return self.down(F.silu(self.gate(x)) * self.up(x))
        act = F.gelu if self.kind == "gelu" else F.relu
        return self.down(act(self.up(x)))


# region moe
class MoE(nn.Module):
    """把 SwiGLU 前馈层拆成若干个专家。每个专家的隐藏宽度 = 总宽度 / 专家数；每个 token 只用 top-k 个（加上共享专家）。
    为了在 CPU 上写得简单，所有专家都对所有 token 算一遍，再用稀疏的门控权重（没选中的为 0）加权：
    结果和梯度都与“只算选中的专家”相同，只是不省计算。"""

    def __init__(self, c, total_hidden):
        super().__init__()
        self.c, E = c, c.experts + c.shared
        h = total_hidden // E
        self.w_gate = nn.Parameter(torch.randn(E, c.d, h) * 0.02)
        self.w_up = nn.Parameter(torch.randn(E, c.d, h) * 0.02)
        self.w_down = nn.Parameter(torch.randn(E, h, c.d) * 0.02)
        self.router = nn.Linear(c.d, c.experts, bias=False)
        self.register_buffer("bias", torch.zeros(c.experts))     # DeepSeek-V3 式：只影响选谁，不影响权重
        self.load = None                                          # 最近一个 batch 每个专家分到的 token 比例
        self.aux = torch.zeros(())

    def forward(self, x):
        c = self.c
        B, T, d = x.shape
        flat = x.reshape(-1, d)
        logits = self.router(flat)
        score = torch.sigmoid(logits) if c.balance == "bias" else torch.softmax(logits, -1)
        pick = (score + self.bias if c.balance == "bias" else score).topk(c.topk, -1).indices
        mask = torch.zeros_like(score).scatter_(1, pick, 1.0)
        gate = score * mask
        if c.balance == "bias":                                   # 选中的几个专家的分数重新归一
            gate = gate / gate.sum(-1, keepdim=True)
        self.load = mask.mean(0).detach() * c.experts / c.topk    # 平均为 1；最大值减 1 即 MaxVio
        if c.balance == "aux" and self.training:                  # Switch：E · Σ_i（分到的比例 f_i × 平均路由概率 P_i）
            self.aux = c.experts * (mask.mean(0) / c.topk * score.mean(0)).sum()
        if c.balance == "bias" and self.training:                 # 负载低于平均的专家偏置加 u，高于平均的减 u
            with torch.no_grad():
                self.bias += 1e-2 * torch.sign(1.0 - self.load)
        if c.shared:
            gate = torch.cat([gate, torch.ones(len(flat), c.shared)], 1)
        h = F.silu(torch.einsum("nd,edh->enh", flat, self.w_gate)) * torch.einsum("nd,edh->enh", flat, self.w_up)
        y = torch.einsum("enh,ehd->end", h, self.w_down)
        return (y * gate.T[..., None]).sum(0).view(B, T, d)
# endregion moe


class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.c = c
        self.n1, self.n2 = make_norm(c), make_norm(c)
        if c.norm == "peri":
            self.o1, self.o2 = make_norm(c), make_norm(c)
        self.attn = Attention(c)
        self.ffn = MoE(c, 4 * c.hidden) if c.experts else FFN(c)

    # 把一个 Block 拆成两个“子层”，残差流的几种新结构（第 2.2 章）都按子层来连
    def sub(self, i, x):
        f, n = (self.attn, self.n1) if i == 0 else (self.ffn, self.n2)
        y = f(n(x))
        if self.c.norm == "peri":
            y = (self.o1 if i == 0 else self.o2)(y)
        return y

    # region block
    def forward(self, x):
        c = self.c
        if c.parallel:                                            # GPT-J / PaLM：同一个输入，两个分支相加
            h = self.n1(x)
            return x + self.attn(h) + self.ffn(h)
        if c.norm == "post":                                      # 2017 原版：先相加再归一化
            x = self.n1(x + self.attn(x))
            return self.n2(x + self.ffn(x))
        x = x + self.sub(0, x)                                    # pre：x + f(N(x))；peri 在 f 之后再归一化一次
        return x + self.sub(1, x)
    # endregion block


# region residual
def sinkhorn(logits, iters=20):
    """Sinkhorn-Knopp：把 exp(logits) 交替按列、按行归一，得到近似双随机矩阵（每行、每列和都为 1）。"""
    m = logits.exp()
    for _ in range(iters):
        m = m / m.sum(-2, keepdim=True)
        m = m / m.sum(-1, keepdim=True)
    return m


class HyperResidual(nn.Module):
    """超连接（HC）与流形约束超连接（mHC），静态版本：n 条残差流 H（n × d）。每个子层
         输入  h = Σ_k a_k H_k                 （a：读哪几条流）
         输出  H ← R H + b ⊗ f(N(h))           （R：流之间怎样混合；b：结果写回哪几条流）
    HC 的 R、a、b 不受约束（R 初始化为单位阵）；mHC 把 R 约束成双随机矩阵（Sinkhorn），a 用 sigmoid、b 用 2·sigmoid。
    论文里这些系数还会随输入动态变化，这里只用静态的部分，方便看清“很多层的 R 连乘以后会怎样”。"""

    def __init__(self, c, n_sub):
        super().__init__()
        n, self.kind = c.streams, c.residual
        if self.kind == "hc":
            self.R = nn.Parameter(torch.eye(n).repeat(n_sub, 1, 1))
            a = torch.zeros(n_sub, n)
            a[torch.arange(n_sub), torch.arange(n_sub) % n] = 1.0              # 第 i 个子层先读第 i mod n 条流
            self.a = nn.Parameter(a)
            self.b = nn.Parameter(torch.ones(n_sub, n))
        else:
            self.R = nn.Parameter(torch.eye(n).repeat(n_sub, 1, 1) * 4.0)       # exp 之后对角占优，接近单位阵
            self.a = nn.Parameter(torch.full((n_sub, n), -1.0))
            self.b = nn.Parameter(torch.zeros(n_sub, n))

    def mats(self, i):
        if self.kind == "hc":
            return self.R[i], self.a[i], self.b[i]
        return sinkhorn(self.R[i]), torch.sigmoid(self.a[i]), 2 * torch.sigmoid(self.b[i])

    def gain(self):
        """所有子层的 R 连乘起来，看信号被放大了多少：前向是最大行和，反向是最大列和（mHC 论文的 Amax gain）。"""
        P = torch.eye(self.R.shape[-1])
        for i in range(self.R.shape[0]):
            P = self.mats(i)[0] @ P
        return P.abs().sum(-1).max().item(), P.abs().sum(-2).max().item()
# endregion residual


class LM(nn.Module):
    def __init__(self, c: Cfg):
        super().__init__()
        self.c = c
        self.embed = nn.Embedding(c.vocab + (1 if not c.causal else 0), c.d)   # 掩码扩散多一个 [MASK]
        if c.lstm:
            self.rnn = nn.LSTM(c.d, c.d, num_layers=c.layers, batch_first=True)
        else:
            self.blocks = nn.ModuleList(Block(c) for _ in range(c.layers))
        if c.pos == "learned":
            self.pos = nn.Parameter(torch.zeros(1, 1024, c.d))
        n_sub = 2 * c.layers
        if c.residual in ("hc", "mhc"):
            self.hyper = HyperResidual(c, n_sub)
        elif c.residual == "attnres":                                         # 每个子层一个伪 query，零初始化 → 均匀平均
            self.w_res = nn.Parameter(torch.zeros(n_sub + 1, c.d))
            self.k_norm = nn.RMSNorm(c.d)
        elif c.residual == "dense":                                           # DenseFormer：第 i 个 Block 之后对前面所有输出加权
            self.alpha = nn.Parameter(torch.stack([torch.eye(c.layers + 1)[i] for i in range(1, c.layers + 1)]))
        if c.mtp:
            self.mtp_proj = nn.Linear(2 * c.d, c.d, bias=False)
            self.mtp_n1, self.mtp_n2 = nn.RMSNorm(c.d), nn.RMSNorm(c.d)
            self.mtp_block = Block(replace(c, experts=0, residual="plain"))
        self.norm = make_norm(c)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, std=0.02)
        nn.init.normal_(self.embed.weight, std=0.02)
        if not c.lstm:
            with torch.no_grad():
                for b in self.blocks:
                    b.attn.out.weight.mul_((2 * c.layers) ** -0.5)
                    if isinstance(b.ffn, FFN):
                        b.ffn.down.weight.mul_((2 * c.layers) ** -0.5)
                    else:
                        b.ffn.w_down.mul_((2 * c.layers) ** -0.5)

    def sinusoid(self, T):
        pos = torch.arange(T, dtype=torch.float32)[:, None]
        inv = 10000.0 ** (-torch.arange(0, self.c.d, 2, dtype=torch.float32) / self.c.d)
        return torch.stack([(pos * inv).sin(), (pos * inv).cos()], -1).flatten(-2)

    def trunk(self, idx):
        c = self.c
        x = self.embed(idx)
        T = idx.shape[1]
        if c.pos == "sinusoidal":
            x = x + self.sinusoid(T) * 0.02                                   # 原版是 嵌入·√d + 位置，两者同量级；这里嵌入标准差 0.02，位置也缩到 0.02
        elif c.pos == "learned":
            x = x + self.pos[:, :T]
        if c.lstm:
            return self.rnn(x)[0]
        if c.residual == "plain" or c.parallel or c.norm == "post":
            for b in self.blocks:
                x = b(x)
            return x
        subs = [(b, i) for b in self.blocks for i in (0, 1)]
        if c.residual in ("hc", "mhc"):
            H = x[None].repeat(c.streams, 1, 1, 1)                            # n 条流都从嵌入开始
            for j, (b, i) in enumerate(subs):
                R, a, bb = self.hyper.mats(j)
                y = b.sub(i, torch.einsum("n,nbtd->btd", a, H))
                H = torch.einsum("mn,nbtd->mbtd", R, H) + bb[:, None, None, None] * y
            return H.sum(0)
        if c.residual == "attnres":
            vals = [x]
            for j, (b, i) in enumerate(subs + [(None, None)]):
                V = torch.stack(vals)                                         # (已有个数, B, T, d)
                w = torch.softmax(torch.einsum("d,nbtd->nbt", self.w_res[j], self.k_norm(V)), 0)
                h = torch.einsum("nbt,nbtd->btd", w, V)
                if b is None:
                    return h
                vals.append(b.sub(i, h))
        if c.residual == "dense":
            outs = [x]
            for i, b in enumerate(self.blocks):
                outs.append(b(x))
                x = torch.einsum("n,nbtd->btd", self.alpha[i, :i + 2], torch.stack(outs))
            return x

    def forward(self, idx, hidden=False):
        h = self.trunk(idx)
        logits = self.norm(h) @ self.embed.weight[:self.c.vocab].T
        return (logits, h) if hidden else logits

    def mtp_logits(self, h, idx):
        """DeepSeek-V3 式 MTP（深度 1）：主干在位置 t 的输出，拼上第 t+1 个 token 的嵌入，过一个 Block，预测第 t+2 个 token。"""
        z = self.mtp_proj(torch.cat([self.mtp_n1(h[:, :-1]), self.mtp_n2(self.embed(idx[:, 1:]))], -1))
        return self.norm(self.mtp_block(z)) @ self.embed.weight[:self.c.vocab].T


def n_params(model):
    return sum(p.numel() for p in model.parameters())


# ---------------------------------------------------------------------------
# 缓存与断点（与 attention-lab.py 相同）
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


# region train
def loss_of(model, x, y):
    """主损失 + MoE 的辅助损失（系数 0.01）+ MTP（λ）。掩码扩散的损失见第 2.4 章的 mdm_loss。"""
    c = model.c
    if not c.causal:
        return mdm_loss(model, x)
    logits, h = model(x, hidden=True)
    loss = F.cross_entropy(logits.flatten(0, 1), y.flatten())
    if c.experts and c.balance == "aux":
        loss = loss + 0.01 * sum(b.ffn.aux for b in model.blocks)
    if c.mtp:
        loss = loss + c.mtp * F.cross_entropy(model.mtp_logits(h, x).flatten(0, 1), y[:, 1:].flatten())
    return loss


def train(c: Cfg, seed, steps=STEPS, lr=3e-3, warmup=50, ids=None, log_every=20):
    """AdamW，warmup 后余弦降到峰值的 10%；梯度裁剪 1.0。与 attention-lab.py 的配方相同（warmup 可调）。"""
    torch.manual_seed(seed)                                                   # 种子只决定初始参数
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
        x, y = batch(s, ids)
        loss = loss_of(model, x, y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if log_every and (s + 1) % log_every == 0:
            curve.append((s + 1, loss.item()))
    return model, curve
# endregion train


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


def run(key, c: Cfg, seed, eval_ids=None, **kw):
    def fn():
        model, curve = train(c, seed, **kw)
        loss, bpc = evaluate(model, eval_ids) if c.causal else mdm_eval(model)
        return model, {"val": loss, "bpc": bpc, "params": n_params(model), "curve": curve}
    return cached(key, lambda: LM(c), fn)


def mean(xs):
    return sum(xs) / len(xs)


def spread(xs):
    return f"{mean(xs):.3f}（{min(xs):.3f}～{max(xs):.3f}）" if len(xs) > 1 else f"{xs[0]:.3f}"


def export(name, value):
    EXPORT[name] = value


# region mdm
def mdm_loss(model, x):
    """掩码扩散（LLaDA 式）：每条序列抽 t ~ U(0, 1)，每个字以概率 t 换成 [MASK]，只在被遮住的位置上算交叉熵，再除以 t。
    这是负对数似然的上界（ELBO），所以“越低越好”，但只能和自回归的损失比大小，不能当成精确值。"""
    B, T = x.shape
    t = torch.rand(B, 1).clamp_min(1e-3)
    m = torch.rand(B, T) < t
    logits = model(torch.where(m, model.c.vocab, x))
    ce = F.cross_entropy(logits.flatten(0, 1), x.flatten(), reduction="none").view(B, T)
    return ((ce * m) / t).sum() / (B * T)


@torch.no_grad()
def mdm_eval(model, samples=8):
    """在验证集上对每段抽 samples 个 t 取平均，得到每个字的 ELBO（nats）和对应的 BPC 上界。"""
    model.eval()
    g = torch.Generator().manual_seed(0)
    n = len(val_ids) // CONTEXT * CONTEXT
    xs = val_ids[:n].view(-1, CONTEXT)
    total = 0.0
    for _ in range(samples):
        for i in range(0, len(xs), 32):
            x = xs[i:i + 32]
            t = torch.rand(len(x), 1, generator=g).clamp_min(1e-3)
            m = torch.rand(x.shape, generator=g) < t
            ce = F.cross_entropy(model(torch.where(m, model.c.vocab, x)).flatten(0, 1), x.flatten(), reduction="none")
            total += ((ce.view(x.shape) * m) / t).sum().item()
    model.train()
    per_tok = total / samples / xs.numel()
    return per_tok, per_tok / math.log(2) * xs.numel() / (VAL_CHARS * n / len(val_ids))
# endregion mdm


BASE = Cfg()                                                                   # LLaMA 配方：Pre-RMSNorm、SwiGLU、RoPE，4 层


def base_runs():
    return [run(f"base-s{s}", BASE, s) for s in SEEDS]


# =====================================================================
# 第 2.0 章：几代架构放在同一份数据上
# =====================================================================
if want("history"):
    print("\n=== 第 2.0 章：LSTM、2017 原版 Transformer、GPT-2、LLaMA 配方 ===")
    # region history
    # 参数量对齐（约 79 万个非嵌入参数）、同样的数据和步数，只换架构这一代的“标准配置”：
    GENERATIONS = {
        "LSTM（6 层）": Cfg(lstm=True, layers=6),
        "Transformer 2017（Post-LN、ReLU、正弦位置）": Cfg(norm="post", norm_type="ln", ffn="relu", hidden=512, pos="sinusoidal"),
        "GPT-2 2019（Pre-LN、GELU、可学习位置）": Cfg(norm_type="ln", ffn="gelu", hidden=512, pos="learned"),
        "LLaMA 2023（Pre-RMSNorm、SwiGLU、RoPE）": BASE,
    }
    hist = {}
    for name, c in GENERATIONS.items():
        rows = [base_runs()[i] if c is BASE else run(f"hist-{name.split('（')[0]}-s{s}", c, s) for i, s in enumerate(SEEDS)]
        hist[name] = [m for _, m in rows]
        n_body = rows[0][1]["params"] - VOCAB * 128 - (1024 * 128 if c.pos == "learned" else 0)
        print(f"{name:<34} 非嵌入参数 {n_body:,}  验证损失 {spread([m['val'] for m in hist[name]])}")
    # 2017 原版在这个学习率下训不动；按原版的习惯把峰值学习率降到 1e-3、预热拉长到 200 步再试一次。
    slow = [run(f"hist-T2017-slow-s{s}", GENERATIONS["Transformer 2017（Post-LN、ReLU、正弦位置）"], s, lr=1e-3, warmup=200)[1]
            for s in SEEDS]
    hist["Transformer 2017，学习率 1e-3、预热 200 步"] = slow
    print(f"Transformer 2017，学习率 1e-3、预热 200 步      验证损失 {spread([m['val'] for m in slow])}")
    # endregion history
    export("history", hist)


# =====================================================================
# 第 2.1 章：Block 内部
# =====================================================================
if want("block"):
    print("\n=== 第 2.1 章：归一化的位置、门控前馈层、并行块 ===")
    # region block-norm
    # 8 层，峰值学习率 3e-3（本书小模型的默认）：三种归一化位置，不预热（warmup=1）和预热 50 步。
    norm_rows = {}
    for norm in ("post", "pre", "peri"):
        for warm in (1, 50):
            c = Cfg(norm=norm, layers=8)
            rows = [run(f"norm-{norm}-w{warm}-s{s}", c, s, warmup=warm)[1] for s in SEEDS]
            norm_rows[f"{norm}|{warm}"] = rows
            print(f"8 层 {norm:<4} 预热 {warm:>2} 步：验证损失 {spread([r['val'] for r in rows])}")
    # Post-LN 换成 2017 年的习惯：峰值学习率 1e-3，不预热和预热 200 步（Xiong 等 2020 说预热对 Post-LN 必不可少）。
    for warm in (1, 200):
        rows = [run(f"norm-post-lr1e-3-w{warm}-s{s}", Cfg(norm="post", layers=8), s, lr=1e-3, warmup=warm)[1] for s in SEEDS]
        norm_rows[f"post-lr1e-3|{warm}"] = rows
        print(f"8 层 post 学习率 1e-3 预热 {warm:>3} 步：验证损失 {spread([r['val'] for r in rows])}")
    # endregion block-norm

    # region block-ffn
    # 4 层，参数量对齐：SwiGLU（隐藏 344）、GELU（隐藏 512）、注意力与前馈层并行。
    ffn_rows = {"SwiGLU（LLaMA 配方）": [m for _, m in base_runs()]}
    for name, c in (("GELU（隐藏 512）", Cfg(ffn="gelu", hidden=512)), ("并行块（SwiGLU）", Cfg(parallel=True))):
        ffn_rows[name] = [run(f"ffn-{name.split('（')[0]}-s{s}", c, s)[1] for s in SEEDS]
    for name, rows in ffn_rows.items():
        print(f"{name:<18} 参数 {rows[0]['params']:,}  验证损失 {spread([r['val'] for r in rows])}")
    # endregion block-ffn
    export("block", {"norm": norm_rows, "ffn": ffn_rows})


# =====================================================================
# 第 2.2 章：残差流
# =====================================================================
if want("residual"):
    print("\n=== 第 2.2 章：超连接、流形约束超连接、注意力残差、DenseFormer ===")
    # region residual-run
    # 8 层（16 个子层），其余同 LLaMA 配方。
    RES = {"普通残差": Cfg(layers=8), "HC（4 条流）": Cfg(layers=8, residual="hc"),
           "mHC（4 条流，双随机）": Cfg(layers=8, residual="mhc"), "注意力残差": Cfg(layers=8, residual="attnres"),
           "DenseFormer": Cfg(layers=8, residual="dense")}
    res_rows = {}
    for name, c in RES.items():
        rows = []
        for s in SEEDS:
            m, met = run(f"res-{c.residual}-s{s}", c, s)
            extra = {"gain": m.hyper.gain()} if c.residual in ("hc", "mhc") else {}
            rows.append({**met, **extra})
        res_rows[name] = rows
        g = f"  R 连乘的放大倍数（前向 / 反向）{mean([r['gain'][0] for r in rows]):.2f} / {mean([r['gain'][1] for r in rows]):.2f}" \
            if "gain" in rows[0] else ""
        print(f"{name:<16} 参数 {rows[0]['params']:,}  验证损失 {spread([r['val'] for r in rows])}{g}")
    # endregion residual-run

    # region residual-depth
    # 不训练：随机的 R = I + εN 连乘 16、32、64 层，放大倍数怎样随深度增长；Sinkhorn 投影之后呢。
    gen = torch.Generator().manual_seed(0)
    depth_rows = {}
    for depth in (16, 32, 64):
        free, ds = [], []
        for _ in range(200):
            N = torch.randn(depth, 4, 4, generator=gen)
            P1, P2 = torch.eye(4), torch.eye(4)
            for l in range(depth):
                P1 = (torch.eye(4) + 0.3 * N[l]) @ P1
                P2 = sinkhorn(4 * torch.eye(4) + 4 * 0.3 * N[l]) @ P2
            free.append(P1.abs().sum(-1).max().item())
            ds.append(P2.abs().sum(-1).max().item())
        free.sort(), ds.sort()
        depth_rows[depth] = (free[100], free[-1], ds[-1])
        print(f"{depth:>2} 个子层：不受约束 中位数 {free[100]:8.1f}  最大 {free[-1]:10.1f}   双随机 最大 {ds[-1]:.3f}")
    # endregion residual-depth
    export("residual", {"runs": res_rows, "depth": depth_rows})


# =====================================================================
# 第 2.3 章：MoE
# =====================================================================
if want("moe"):
    print("\n=== 第 2.3 章：粗粒度与细粒度专家、共享专家、负载均衡 ===")
    # region moe-run
    # 4 层。所有 MoE 的专家总宽度都是 4 × 344（总参数约为稠密的 4 倍），每个 token 激活的宽度都是 344。
    MOES = {"稠密（激活参数相同）": BASE,
            "粗粒度：4 个专家选 1": Cfg(experts=4, topk=1),
            "细粒度：16 个专家选 4": Cfg(experts=16, topk=4),
            "细粒度 + 共享：15 选 3 + 1 个共享": Cfg(experts=15, topk=3, shared=1),
            "细粒度，偏置均衡（无辅助损失）": Cfg(experts=16, topk=4, balance="bias"),
            "细粒度，不做均衡": Cfg(experts=16, topk=4, balance="none")}
    moe_rows = {}
    for name, c in MOES.items():
        rows = []
        for s in SEEDS:
            m, met = base_runs()[SEEDS.index(s)] if c is BASE else run(f"moe-{c.experts}-{c.topk}-{c.shared}-{c.balance}-s{s}", c, s)
            if c.experts:
                with torch.no_grad():
                    m.eval()
                    m(val_ids[:32 * CONTEXT].view(32, CONTEXT))
                    met = {**met, "maxvio": mean([b.ffn.load.max().item() - 1 for b in m.blocks])}
            rows.append(met)
        moe_rows[name] = rows
        vio = f"  最忙的专家是平均的 {1 + mean([r['maxvio'] for r in rows]):.2f} 倍" if "maxvio" in rows[0] else ""
        print(f"{name:<22} 参数 {rows[0]['params']:,}  验证损失 {spread([r['val'] for r in rows])}{vio}")
    # endregion moe-run
    export("moe", moe_rows)


# =====================================================================
# 第 2.4 章：输入输出与训练目标
# =====================================================================
if want("io"):
    print("\n=== 第 2.4 章：多 token 预测、掩码扩散、按字与 BPE ===")
    # region io-mtp
    # DeepSeek-V3 式 MTP（λ = 0.3）：只用主头评估下一个字；再看第 2 个 token 的头猜得准不准（按目标是不是标点分开）。
    mtp_rows = {"只预测下一个字": [m for _, m in base_runs()]}
    accs = []
    for s in SEEDS:
        m, met = run(f"mtp-0.3-s{s}", Cfg(mtp=0.3), s)
        mtp_rows.setdefault("加 MTP（λ = 0.3）", []).append(met)
        with torch.no_grad():
            x = val_ids[:64 * CONTEXT].view(64, CONTEXT)
            m.eval()
            _, h = m(x, hidden=True)
            pred = m.mtp_logits(h, x)[:, :-1].argmax(-1)                     # 位置 t 预测第 t+2 个字
            tgt = x[:, 2:]
            is_p = torch.isin(tgt, PUNCT)
            accs.append(((pred == tgt)[is_p].float().mean().item(), (pred == tgt)[~is_p].float().mean().item()))
    for name, rows in mtp_rows.items():
        print(f"{name:<16} 验证损失 {spread([r['val'] for r in rows])}")
    print(f"MTP 头猜第 t+2 个字：目标是标点时准确率 {mean([a[0] for a in accs]):.0%}，是汉字时 {mean([a[1] for a in accs]):.0%}")
    # endregion io-mtp

    # region io-mdm
    # 掩码扩散：同样的 Transformer，去掉因果掩码，多一个 [MASK]；损失是负对数似然的上界。
    mdm = [run(f"mdm-s{s}", Cfg(causal=False), s)[1] for s in SEEDS]
    ar_bpc = [m["bpc"] for _, m in base_runs()]
    print(f"自回归：每字 {mean(ar_bpc):.3f} 比特   掩码扩散：每字 ≤ {mean([m['bpc'] for m in mdm]):.3f} 比特（上界）")
    # endregion io-mdm

    # region io-bpe
    # 按字与 BPE：BPE 在训练集上训练（字母表是训练集里全部约 5600 个字，标点单独切开），词表 8192；
    # 比较“每个字的比特数”（BPC）。按字的模型只收 2000 个常用字，其余记作 <unk>，BPE 没有这一步。
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers
    bpe = Tokenizer(models.BPE(unk_token="<unk>"))
    bpe.pre_tokenizer = pre_tokenizers.Punctuation()                          # 标点单独成段，BPE 只在两个标点之间合并
    bpe.train_from_iterator(train_txt, trainers.BpeTrainer(vocab_size=8192, special_tokens=["<bos>", "<unk>"], show_progress=False))
    enc = lambda t: bpe.encode(t).ids
    b_train, b_val = to_stream(train_txt, enc), to_stream(val_txt, enc)
    print(f"BPE 词表 {bpe.get_vocab_size()}：验证集 {len(val_ids):,} 个字 → {len(b_val):,} 个 token（每个 token {len(val_ids) / len(b_val):.2f} 个字）")
    bpe_rows = []
    for s in SEEDS:
        def fn(s=s):
            model, curve = train(Cfg(vocab=bpe.get_vocab_size()), s, ids=b_train)
            loss, _ = evaluate(model, b_val)
            n = (len(b_val) - 1) // CONTEXT * CONTEXT
            bpc = loss * n / math.log(2) / (VAL_CHARS * n / (len(b_val) - 1))
            return model, {"val": loss, "bpc": bpc, "params": n_params(model), "curve": curve}
        bpe_rows.append(cached(f"bpe-s{s}", lambda: LM(Cfg(vocab=bpe.get_vocab_size())), fn)[1])
    print(f"按字：每字 {mean(ar_bpc):.3f} 比特（参数 {base_runs()[0][1]['params']:,}）   "
          f"BPE：每字 {mean([r['bpc'] for r in bpe_rows]):.3f} 比特（参数 {bpe_rows[0]['params']:,}；同样 600 步、每步同样多的 token）")
    # 按字的模型把生僻字都记成 <unk>，猜中 <unk> 不等于猜中是哪个字。补上这部分：每个 <unk> 位置，
    # 再按训练集里生僻字的频率（加一平滑）算“具体是哪个字”要多少比特，摊到每个字上。
    rare = {}
    for t in train_txt:
        for ch in t:
            if ch not in stoi:
                rare[ch] = rare.get(ch, 0) + 1
    tot = sum(rare.values()) + len(rare) + 1
    val_chars = [ch for t in val_txt for ch in t]
    extra = sum(-math.log2((rare.get(ch, 0) + 1) / tot) for ch in val_chars if ch not in stoi) / VAL_CHARS
    print(f"验证集里 {sum(ch not in stoi for ch in val_chars) / len(val_chars):.1%} 的字是 <unk>；补上“是哪个生僻字”的比特以后，"
          f"按字：每字 {mean(ar_bpc) + extra:.3f} 比特")
    # endregion io-bpe
    export("io", {"mtp": mtp_rows, "mtp_acc": accs, "mdm": mdm, "ar_bpc": ar_bpc, "bpe": bpe_rows, "unk_extra": extra})


if args.export:
    old = json.loads(args.export.read_text(encoding="utf-8")) if args.export.exists() else {}
    old.update(EXPORT)
    args.export.parent.mkdir(parents=True, exist_ok=True)
    args.export.write_text(json.dumps(old, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", args.export)
