# 《思考与行动之间》专题一（注意力机制）1.4–1.9 的对照实验
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/  专题一的 1.4 至 1.9 章
#
# 依赖：torch（pip install torch）。语料是 TinyLLM 的统一唐诗语料，当前目录没有 tang-poems.jsonl
# 时会从网站下载一份（约 4 MB）并核对校验值。按字建词表（训练集里最常见的 2000 个字），不需要分词器。
#
#   python attention-lab.py --part kv        # 第 1.4 章：MHA / GQA / MQA / MLA
#   python attention-lab.py --part rope      # 第 1.5 章：RoPE 的“远程衰减”、YaRN 的温度
#   python attention-lab.py --part sink      # 第 1.6 章：注意力汇聚、汇聚分数、输出门
#   python attention-lab.py --part linear    # 第 1.7 章：线性注意力、Mamba-2 式衰减、DeltaNet
#   python attention-lab.py --part sparse    # 第 1.8 章：top-k 稀疏、块选择、DSA 式索引器
#   python attention-lab.py --part hybrid    # 第 1.9 章：线性层与完整注意力层的搭配
#   python attention-lab.py --part numerics  # 第 1.6 章：学习率调大时的注意力 logit 增长、QK-Norm、软上限
#   python attention-lab.py --part frontier  # 第 1.13 章：差分注意力、sigmoid 注意力、遗忘门注意力（FoX）
#   python attention-lab.py                  # 全部（4 核 CPU 约 2.5 小时；缓存可续跑）
#
# 每次训练的结果缓存在 .cache/attention-lab/，中断后重跑会接着算；机器慢可以加 --max-seconds 分几次跑。
# 所有对比都按同一组预先抽好的 batch 训练（单独的 torch.Generator），随机种子只决定初始参数。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import json
import math
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

parser = argparse.ArgumentParser()
parser.add_argument("--part", default="all", choices=["kv", "rope", "sink", "numerics", "linear", "sparse", "hybrid", "frontier", "all"])
parser.add_argument("--seeds", default="0,1,2", help="逗号分隔的种子，默认 0,1,2")
parser.add_argument("--cache", type=Path, default=Path(".cache/attention-lab"))
parser.add_argument("--max-seconds", type=float, default=None, help="本次最多训练这么多秒，没跑完就退出，下次接着算")
parser.add_argument("--threads", type=int, default=4)
parser.add_argument("--export", type=Path, default=None, help="把汇总结果写进这个 JSON（按 part 合并）")
args = parser.parse_args()
torch.set_num_threads(args.threads)
SEEDS = [int(s) for s in args.seeds.split(",")]
PART = args.part
want = lambda p: PART in (p, "all")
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

# ---------------------------------------------------------------------------
# region data
# 按字建词表：0 = <bos>（每首诗开头），1 = <unk>，其余是训练集里最常见的 2000 个字（覆盖 96% 的字次）。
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

def batch(step, context=CONTEXT, bsz=BATCH):
    idx = PLAN[step % len(PLAN), :bsz][:, None] % (len(train_ids) - context - 1) + torch.arange(context + 1)
    return train_ids[idx[:, :-1]], train_ids[idx[:, 1:]]

@torch.no_grad()
def evaluate(model, context=CONTEXT, ids=None):
    """验证集（训练时没见过的诗）上每个字的平均损失（nats），按 context 长度不重叠切块。"""
    ids = val_ids if ids is None else ids
    model.eval()
    n = (len(ids) - 1) // context * context
    xs, ys = ids[:n].view(-1, context), ids[1:n + 1].view(-1, context)
    total = sum(F.cross_entropy(model(xs[i:i + 32]).flatten(0, 1), ys[i:i + 32].flatten(), reduction="sum").item()
                for i in range(0, len(xs), 32))
    model.train()
    return total / ys.numel()
# endregion data

print(f"PyTorch {torch.__version__}；词表 {VOCAB}；训练流 {len(train_ids):,} 字，验证流 {len(val_ids):,} 字")

# ---------------------------------------------------------------------------
# 模型。结构与 TinyLLM 第 12 章的主线相同（RMSNorm、SwiGLU、RoPE、输入输出共享权重），
# 只有“混合 token”的那一层可以换：pattern 里每个字母是一层，A = 完整注意力，S = 滑动窗口注意力，
# 其余字母是第 1.7 章的线性层。注意力内部的变体（GQA、MLA、汇聚、门控）由 Cfg 的字段控制。

@dataclass
class Cfg:
    d: int = 128
    heads: int = 8
    head_dim: int = 16
    kv_heads: int = 8              # = heads 为 MHA，1 为 MQA，其余为 GQA
    mla: bool = False              # 第 1.4 章：多头潜在注意力
    mla_dc: int = 64               # 潜在向量维度 d_c（论文取 4·d_h）
    mla_dr: int = 8                # 解耦的 RoPE 维度 d_h^R（论文取 d_h/2）
    ffn: int = 344                 # SwiGLU 隐藏层；比较不同注意力时用它把总参数量对齐
    pattern: str = "AAAA"
    window: int = 32               # S 层的窗口
    rope_base: float = 10000.0
    nope: bool = False             # 不用位置编码
    sink_logit: bool = False       # 第 1.6 章：gpt-oss 式每头一个可学习的“汇聚”分数
    gate: bool = False             # 第 1.6 章：SDPA 输出后的逐元素 sigmoid 门（Qiu 等的 G1）
    sink_token: bool = False       # 第 1.6 章：StreamingLLM 式在每个样本前加一个可学习的汇聚 token
    lin_heads: int = 4             # 第 1.7 章：线性层的头数（每头状态 d_k × d_v）
    lin_dim: int = 32
    conv: bool = False             # 第 1.7、1.9 章：混合层输入先过一个长度 4 的因果深度卷积（线性注意力的标准配置）
    qk_norm: bool = False          # 第 1.6 章：q、k 打分前先各自做 RMSNorm（每头）
    softcap: float = 0.0           # 第 1.6 章：Gemma 2 式软上限 cap·tanh(s/cap)，0 表示不用
    variant: str = "softmax"       # 第 1.13 章："diff" 差分注意力、"sigmoid" sigmoid 注意力、"fox" 遗忘门注意力


# 第 1.5 章评估长上下文时临时替换旋转频率（inv）和注意力分数的缩放（YaRN 的温度）。
ROPE_EVAL = {"inv": None, "logit_scale": 1.0}


def rope(x, pos, base, dims):
    """对 x 的最后 dims 维做旋转；pos 是每个位置的编号（可以不连续，第 1.6 章的流式评估要用）。"""
    if dims == 0:
        return x
    keep, r = x[..., :-dims], x[..., -dims:]
    inv = base ** (-torch.arange(0, dims, 2, dtype=torch.float32) / dims)
    if ROPE_EVAL["inv"] is not None and ROPE_EVAL["inv"].numel() == inv.numel():
        inv = ROPE_EVAL["inv"]
    ang = pos.to(torch.float32)[:, None] * inv
    cos, sin = ang.cos(), ang.sin()
    r1, r2 = r[..., 0::2], r[..., 1::2]
    r = torch.stack([r1 * cos - r2 * sin, r1 * sin + r2 * cos], -1).flatten(-2)
    return torch.cat([keep, r], -1)


# region attention
class Attention(nn.Module):
    """MHA / GQA / MQA / MLA，外加第 1.6 章的汇聚分数与输出门。
    project() 给出还没旋转的 q、k、v；attend() 按给定的位置编号旋转、打分、加权求和。拆成两步，
    是为了让流式评估（1.6）和稀疏评估（1.8）可以自己决定“哪些 key 参与、位置怎么编号”。"""

    def __init__(self, c: Cfg, window=None):
        super().__init__()
        self.c, self.window = c, window
        H, hd = c.heads, c.head_dim
        if c.mla:
            self.rope_dims = 0 if c.nope else c.mla_dr
            self.wq = nn.Linear(c.d, H * (hd + c.mla_dr), bias=False)          # 每头：内容部分 + 位置部分
            self.w_dkv = nn.Linear(c.d, c.mla_dc, bias=False)                  # 压缩：h → c^KV（缓存的就是它）
            self.kv_norm = nn.RMSNorm(c.mla_dc)
            self.w_uk = nn.Linear(c.mla_dc, H * hd, bias=False)                # 解压出每头的 k^C
            self.w_uv = nn.Linear(c.mla_dc, H * hd, bias=False)                # 解压出每头的 v
            self.w_kr = nn.Linear(c.d, c.mla_dr, bias=False)                   # 所有头共用的位置 key（也要缓存）
        else:
            self.rope_dims = 0 if c.nope else hd
            self.wq = nn.Linear(c.d, H * hd, bias=False)
            self.wk = nn.Linear(c.d, c.kv_heads * hd, bias=False)
            self.wv = nn.Linear(c.d, c.kv_heads * hd, bias=False)
        self.wo = nn.Linear(H * hd, c.d, bias=False)
        if c.sink_logit:
            self.sink = nn.Parameter(torch.zeros(H))
        if c.gate:
            self.wg = nn.Linear(c.d, H * hd, bias=False)
        self.capture = None                                                    # 需要时存下注意力权重
        self.select = None                                                     # 第 1.8 章：稀疏选择，返回新的 keep 掩码
        if c.conv:
            self.conv = nn.Conv1d(c.d, c.d, 4, groups=c.d, padding=3)
        self.logit_max = None                                                  # 需要时记下注意力 logit 的最大绝对值
        if c.qk_norm:
            self.q_norm, self.k_norm = nn.RMSNorm(hd), nn.RMSNorm(hd)
        if c.variant == "diff":                                                # λ = exp(λq1·λk1) − exp(λq2·λk2) + λ_init
            self.lam = nn.Parameter(torch.randn(4, hd // 2) * 0.1)
            self.lam_init = 0.8                                                # 由 LM 按层号改写
            self.head_norm = nn.RMSNorm(hd)
        if c.variant == "fox":                                                 # 每头一个遗忘门 f_t = σ(w·x_t + b)
            self.wf = nn.Linear(c.d, H, bias=True)
            with torch.no_grad():                                              # 开始时 f 在 0.9～0.999 之间，几乎不遗忘
                f0 = torch.linspace(0.9, 0.999, H)
                self.wf.bias.copy_(torch.log(f0 / (1 - f0)))

    def project(self, x):
        B, T, _ = x.shape
        c, H, hd = self.c, self.c.heads, self.c.head_dim
        if c.conv:
            x = self.conv(x.transpose(1, 2))[..., :T].transpose(1, 2)
        if c.mla:
            q = self.wq(x).view(B, T, H, hd + c.mla_dr).transpose(1, 2)
            ckv = self.kv_norm(self.w_dkv(x))
            k_c = self.w_uk(ckv).view(B, T, H, hd).transpose(1, 2)
            k_r = self.w_kr(x)[:, None].expand(B, H, T, c.mla_dr)
            k = torch.cat([k_c, k_r], -1)
            v = self.w_uv(ckv).view(B, T, H, hd).transpose(1, 2)
        else:
            q = self.wq(x).view(B, T, H, hd).transpose(1, 2)
            k = self.wk(x).view(B, T, c.kv_heads, hd).transpose(1, 2)
            v = self.wv(x).view(B, T, c.kv_heads, hd).transpose(1, 2)
            if c.kv_heads != H:                                                # GQA：每组 query 头共用一组 K、V
                k = k.repeat_interleave(H // c.kv_heads, 1)
                v = v.repeat_interleave(H // c.kv_heads, 1)
        return q, k, v

    def attend(self, x, q, k, v, qpos, kpos, keep):
        """keep：形状可广播到 (B, H, Tq, Tk) 的布尔掩码，True 表示这个 key 参与。"""
        B, H, Tq, _ = q.shape
        base, c = self.c.rope_base, self.c
        if c.qk_norm:
            q, k = self.q_norm(q), self.k_norm(k)
        if c.variant == "diff":
            return self.attend_diff(q, k, v, qpos, kpos, keep)
        q, k = rope(q, qpos, base, self.rope_dims), rope(k, kpos, base, self.rope_dims)
        s = (q @ k.transpose(-1, -2)) * (ROPE_EVAL["logit_scale"] / math.sqrt(q.shape[-1]))
        if self.logit_max is not None:
            self.logit_max.append(s.detach().masked_fill(~keep, 0).abs().amax().item())
        if c.softcap:
            s = c.softcap * torch.tanh(s / c.softcap)
        if c.variant == "fox":                                                 # D_ij = Σ_{j<l≤i} log f_l：数据决定的 ALiBi
            cum = torch.cumsum(F.logsigmoid(self.wf(x)), 1).transpose(1, 2)   # (B, H, T)
            s = s + cum[:, :, qpos, None] - cum[:, :, None, kpos]
        if c.variant == "sigmoid":                                             # 不做行归一化；偏置 −log n 让初始权重约 1/n
            p = torch.sigmoid(s - math.log(CONTEXT)) * keep
            o = (p @ v).transpose(1, 2).reshape(B, Tq, -1)
            return self.wo(o)
        s = s.masked_fill(~keep, float("-inf"))
        if self.c.sink_logit:                                                  # 多一列“谁都不看”，只进分母
            s = torch.cat([s, self.sink.view(1, H, 1, 1).expand(B, H, Tq, 1)], -1)
            p = torch.softmax(s, -1)[..., :-1]
        else:
            p = torch.softmax(s, -1)
        if self.capture is not None:
            self.capture.append(p.detach())
        o = (p @ v).transpose(1, 2).reshape(B, Tq, -1)
        if self.c.gate:                                                        # 门由当前 token 的输入决定，逐头逐维
            o = o * torch.sigmoid(self.wg(x))
        return self.wo(o)

    def attend_diff(self, q, k, v, qpos, kpos, keep):
        """差分注意力：q、k 各拆成两半，两张 softmax 图相减；每头输出做 RMSNorm 再乘 (1 − λ_init)。"""
        B, H, Tq, hd = q.shape
        h2 = hd // 2
        maps = []
        for part in (slice(0, h2), slice(h2, hd)):
            qi, ki = rope(q[..., part], qpos, self.c.rope_base, h2), rope(k[..., part], kpos, self.c.rope_base, h2)
            si = (qi @ ki.transpose(-1, -2)) / math.sqrt(h2)
            if self.logit_max is not None:
                self.logit_max.append(si.detach().masked_fill(~keep, 0).abs().amax().item())
            maps.append(torch.softmax(si.masked_fill(~keep, float("-inf")), -1))
        lam = torch.exp(self.lam[0] @ self.lam[1]) - torch.exp(self.lam[2] @ self.lam[3]) + self.lam_init
        p = maps[0] - lam * maps[1]
        if self.capture is not None:
            self.capture.append(p.detach())
        o = self.head_norm(p @ v) * (1 - self.lam_init)
        return self.wo(o.transpose(1, 2).reshape(B, Tq, -1))

    def forward(self, x):
        T = x.shape[1]
        pos = torch.arange(T)
        keep = pos[None, :] <= pos[:, None]
        if self.window:
            keep = keep & (pos[:, None] - pos[None, :] < self.window)
        q, k, v = self.project(x)
        if self.select is not None:
            keep = self.select(self, x, q, k, keep)
        return self.attend(x, q, k, v, pos, pos, keep)
# endregion attention


MIXERS = {}          # 混合层的种类：字母 → 构造函数（A、S 在 Block 里直接处理）

# region linear-mixer
class LinearMixer(nn.Module):
    """第 1.7 章的四种线性层，共用一个外壳：短卷积 → q、k、v（q、k 做 L2 归一化）→ 状态更新 → 每头 RMSNorm → 输出门。
    每个头的状态 S 是 d_v × d_k 的矩阵，四种写法只差状态怎么更新：
      N  线性注意力   S_t = S_{t-1} + v_t k_tᵀ
      M  Mamba-2 式   S_t = α_t S_{t-1} + v_t k_tᵀ                         （α_t ∈ (0,1)，每头一个数，由输入决定）
      D  DeltaNet     S_t = S_{t-1}(I − β_t k_t k_tᵀ) + β_t v_t k_tᵀ          （先擦掉 k_t 方向上的旧值，再写新值）
      G  Gated DeltaNet  S_t = α_t S_{t-1}(I − β_t k_t k_tᵀ) + β_t v_t k_tᵀ
    输出 o_t = S_t q_t。训练用下面 parallel() 里的并行写法，recurrent() 是逐步更新的参照。"""

    def __init__(self, c: Cfg, kind):
        super().__init__()
        self.kind, H, dk = kind, c.lin_heads, c.lin_dim
        self.H, self.dk = H, dk
        self.conv = nn.Conv1d(c.d, c.d, 4, groups=c.d, padding=3) if c.conv else None
        self.wq, self.wk, self.wv = (nn.Linear(c.d, H * dk, bias=False) for _ in range(3))
        self.wb = nn.Linear(c.d, H, bias=True)                                 # β：写入强度
        self.wa = nn.Linear(c.d, H, bias=True)                                 # α：遗忘门（Mamba-2 的 Δt）
        self.A_log = nn.Parameter(torch.zeros(H))
        self.norm = nn.RMSNorm(dk)
        self.wg = nn.Linear(c.d, H * dk, bias=False)
        self.out = nn.Linear(H * dk, c.d, bias=False)

    def gates(self, x):
        B, T, _ = x.shape
        if self.conv is not None:
            x = self.conv(x.transpose(1, 2))[..., :T].transpose(1, 2)
        split = lambda t: t.view(B, T, self.H, self.dk).transpose(1, 2)
        q = F.normalize(split(self.wq(x)), dim=-1)
        k = F.normalize(split(self.wk(x)), dim=-1)
        v = split(self.wv(x))
        beta = torch.sigmoid(self.wb(x)).transpose(1, 2) if self.kind in "DG" else torch.ones(B, self.H, T)
        if self.kind in "MG":                                                  # log α = −exp(A)·softplus(Δt)
            log_a = -torch.exp(self.A_log)[None, :, None] * F.softplus(self.wa(x)).transpose(1, 2)
        else:
            log_a = torch.zeros(B, self.H, T)
        return q, k, v, beta, log_a

    def parallel(self, q, k, v, beta, log_a):
        T = q.shape[2]
        cum = torch.cumsum(log_a, -1)
        diff = cum[..., :, None] - cum[..., None, :]                          # log(γ_t / γ_i)
        causal = torch.tril(torch.ones(T, T, dtype=torch.bool))
        decay = torch.exp(diff.masked_fill(~causal, -1e9))                    # Γ_ti，i ≤ t；其余为 0
        if self.kind in "DG":
            # u_t = β_t (v_t − Σ_{i<t} Γ_ti (k_i·k_t) u_i)  ⇔  (I + diag(β)·strictly_lower(Γ∘KKᵀ)) U = diag(β) V
            A = torch.eye(T) + beta[..., None] * torch.tril(decay * (k @ k.transpose(-1, -2)), -1)
            v = torch.linalg.solve_triangular(A, beta[..., None] * v, upper=False, unitriangular=True)
        return (decay * (q @ k.transpose(-1, -2))) @ v                         # o_t = Σ_{i≤t} Γ_ti (k_i·q_t) u_i

    def recurrent(self, q, k, v, beta, log_a):
        B, H, T, dk = q.shape
        S = torch.zeros(B, H, v.shape[-1], dk, dtype=q.dtype)
        out = []
        for t in range(T):
            kt, vt, qt = k[:, :, t], v[:, :, t], q[:, :, t]
            S = torch.exp(log_a[:, :, t])[..., None, None] * S
            if self.kind in "DG":
                S = S - beta[:, :, t, None, None] * (S @ kt[..., None]) @ kt[..., None, :]
            S = S + beta[:, :, t, None, None] * vt[..., None] @ kt[..., None, :]
            out.append((S @ qt[..., None])[..., 0])
        return torch.stack(out, 2)

    def forward(self, x):
        B, T, _ = x.shape
        o = self.parallel(*self.gates(x))
        o = self.norm(o).transpose(1, 2).reshape(B, T, -1)
        return self.out(o * F.silu(self.wg(x)))


for kind in "NMDG":
    MIXERS[kind] = (lambda k: lambda c: LinearMixer(c, k))(kind)
# endregion linear-mixer


class SwiGLU(nn.Module):
    def __init__(self, d, hidden):
        super().__init__()
        self.gate, self.up = nn.Linear(d, hidden, bias=False), nn.Linear(d, hidden, bias=False)
        self.down = nn.Linear(hidden, d, bias=False)

    def forward(self, x):
        return self.down(F.silu(self.gate(x)) * self.up(x))




class Block(nn.Module):
    def __init__(self, c: Cfg, kind):
        super().__init__()
        self.kind = kind
        self.n1, self.n2 = nn.RMSNorm(c.d), nn.RMSNorm(c.d)
        if kind == "A":
            self.mix = Attention(c)
        elif kind == "S":
            self.mix = Attention(c, window=c.window)
        else:
            self.mix = MIXERS[kind](c)
        self.ffn = SwiGLU(c.d, c.ffn)
        self.resid = None                                                      # 第 1.6 章：需要时记下残差流的最大值

    def forward(self, x):
        x = x + self.mix(self.n1(x))
        x = x + self.ffn(self.n2(x))
        if self.resid is not None:
            self.resid.append(x.detach().abs().amax().item())
        return x


class LM(nn.Module):
    def __init__(self, c: Cfg):
        super().__init__()
        self.c = c
        self.embed = nn.Embedding(VOCAB, c.d)
        if c.sink_token:
            self.sink_emb = nn.Parameter(torch.zeros(1, 1, c.d))
        self.blocks = nn.ModuleList(Block(c, k) for k in c.pattern)
        self.norm = nn.RMSNorm(c.d)
        if c.variant == "diff":                                                # λ_init = 0.8 − 0.6·exp(−0.3·(l−1))
            for i, b in enumerate(self.blocks):
                b.mix.lam_init = 0.8 - 0.6 * math.exp(-0.3 * i)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, std=0.02)
        nn.init.normal_(self.embed.weight, std=0.02)
        with torch.no_grad():
            for b in self.blocks:
                for name in ("wo", "out"):
                    if hasattr(b.mix, name):
                        getattr(b.mix, name).weight.mul_((2 * len(c.pattern)) ** -0.5)
                b.ffn.down.weight.mul_((2 * len(c.pattern)) ** -0.5)
                if isinstance(b.mix, LinearMixer):
                    # 照 Mamba-2 的做法：Δt 初始在 [0.001, 0.1] 内按对数均匀取，A = 1，于是 α = e^{-Δt} 接近 1，
                    # 开始时几乎不遗忘；否则（偏置为 0 时 α ≈ 0.5）状态每一步就丢掉一半。
                    dt = torch.exp(torch.linspace(math.log(1e-3), math.log(1e-1), b.mix.H))
                    b.mix.wa.bias.copy_(dt + torch.log(-torch.expm1(-dt)))      # softplus 的反函数
                    b.mix.wa.weight.zero_()

    def forward(self, idx):
        x = self.embed(idx)
        if self.c.sink_token:                                                  # 汇聚 token 只占位，不参与损失
            x = torch.cat([self.sink_emb.expand(x.shape[0], 1, -1), x], 1)
        for b in self.blocks:
            x = b(x)
        if self.c.sink_token:
            x = x[:, 1:]
        return self.norm(x) @ self.embed.weight.T


def n_params(model):
    return sum(p.numel() for p in model.parameters())


# 缓存与断点：每次训练存一个 .pt（模型参数 + 指标），键就是文件名；
# 超过 --max-seconds 时把训练到一半的状态存成 <键>.part.pt，下次运行从那一步接着训。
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
def train(c: Cfg, seed, steps=STEPS, lr=3e-3, context=CONTEXT, init=None, start=0, log_every=None):
    """AdamW，warmup 50 步后余弦降到峰值的 10%；梯度裁剪 1.0。init 给定时从它继续训练（第 1.4 章的 uptraining）。"""
    torch.manual_seed(seed)                                                   # 种子只决定初始参数
    model = LM(c) if init is None else init
    decay = [p for p in model.parameters() if p.dim() >= 2]
    other = [p for p in model.parameters() if p.dim() < 2]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": 0.1}, {"params": other, "weight_decay": 0.0}],
                            lr=lr, betas=(0.9, 0.95))
    warm = min(50, steps // 10)
    s0, curve = resume(model, opt)                                            # 上次被 --max-seconds 打断时接着训
    for s in range(s0, steps):
        pause(model, opt, s, curve)
        f = (s + 1) / warm if s < warm else 0.1 + 0.45 * (1 + math.cos(math.pi * (s - warm) / max(1, steps - warm)))
        for g in opt.param_groups:
            g["lr"] = lr * f
        x, y = batch(start + s, context)
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if log_every and (s + 1) % log_every == 0:
            curve.append((s + 1, loss.item()))
    return model, curve
# endregion train

# ---------------------------------------------------------------------------
# 缓存：每次训练存一个 .pt（模型参数 + 指标），键就是文件名。


def cached(key, build, fn):
    """fn() 返回 (模型, 指标 dict)。已缓存就直接读；build() 造一个同结构的空模型用来装参数。"""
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


def run(key, c: Cfg, seed, **kw):
    def fn():
        model, curve = train(c, seed, **kw)
        return model, {"val": evaluate(model), "params": n_params(model), "curve": curve}
    return cached(key, lambda: LM(c), fn)


def mean(xs):
    return sum(xs) / len(xs)


def spread(xs):
    return f"{mean(xs):.3f}（{min(xs):.3f}～{max(xs):.3f}）"


def export(name, value):
    EXPORT[name] = value


@torch.no_grad()
def peaks(model):
    """在一个固定的验证 batch 上，记下注意力 logit 的最大绝对值（软上限之前）和残差流的最大绝对值。"""
    for b in model.blocks:
        b.mix.logit_max, b.resid = [], []
    model.eval()
    model(val_ids[:32 * CONTEXT].view(32, CONTEXT))
    model.train()
    out = (max(v for b in model.blocks for v in b.mix.logit_max), max(v for b in model.blocks for v in b.resid))
    for b in model.blocks:
        b.mix.logit_max, b.resid = None, None
    return out


# ---------------------------------------------------------------------------
# region mqar
# 多查询联想回忆（MQAR，Arora 等 2023 的 Zoology）：前面是 n 对“键 值”，后面反复出现其中的键，
# 每次都要说出它对应的值。键从 256 个、值从另外 256 个 token 里随机取；训练时每条样本的 n 在 4～48 之间随机，
# 测试时固定 n。只在被问到的键上计算损失和准确率。所有混合层都带长度 4 的短卷积（见 Cfg.conv）。
NK, MQ_T, MQ_STEPS = 256, 128, 1200


def mqar(bsz, gen, npairs=None, T=MQ_T):
    """Zoology 的格式：前 2n 个位置是 n 对“键 值”；之后是一串“被问到的键 它的值”，只在问到的键上算损失。"""
    n = torch.randint(4, 49, (bsz,), generator=gen) if npairs is None else torch.full((bsz,), npairs)
    keys = torch.argsort(torch.rand(bsz, NK, generator=gen), -1)[:, :48] + 2
    vals = torch.randint(0, NK, (bsz, 48), generator=gen) + 2 + NK
    pos = torch.arange(T)[None]
    pair = pos // 2
    in_pairs = pos < 2 * n[:, None]
    qi = (torch.rand(bsz, T // 2, generator=gen) * n[:, None]).long()
    idx = torch.where(in_pairs, pair, qi.gather(1, (pair - n[:, None]).clamp(0, T // 2 - 1)))
    k_, v_ = keys.gather(1, idx), vals.gather(1, idx)
    x = torch.where(pos % 2 == 0, k_, v_)
    y = torch.full((bsz, T), -100)
    ask = (~in_pairs) & (pos % 2 == 0) & (pos + 1 < T)
    y[ask] = v_[ask]
    return x, y


def train_mqar(c: Cfg, seed, steps=MQ_STEPS, lr=1e-3):
    torch.manual_seed(seed)
    model = LM(c)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.1)
    gen = torch.Generator().manual_seed(1)                                   # 所有模型看同一串样本
    s0, _ = resume(model, opt)
    for _ in range(s0):
        mqar(32, gen)                                                          # 续跑时把数据流快进到同一位置
    for s in range(s0, steps):
        pause(model, opt, s, [])
        f = min(1, (s + 1) / 50) * (0.1 + 0.45 * (1 + math.cos(math.pi * s / steps)))
        for g in opt.param_groups:
            g["lr"] = lr * f
        x, y = mqar(32, gen)
        loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten(), ignore_index=-100)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
    return model


@torch.no_grad()
def mqar_acc(model, npairs):
    x, y = mqar(256, torch.Generator().manual_seed(99), npairs)
    model.eval()
    p = model(x).argmax(-1)
    model.train()
    ask = y != -100
    return (p[ask] == y[ask]).float().mean().item()


def run_mqar(key, c, seed, pairs=(8, 16, 24, 32, 40, 48)):
    def fn():
        m = train_mqar(c, seed)
        return m, {n: mqar_acc(m, n) for n in pairs}
    return cached(key, lambda: LM(c), fn)
# endregion mqar


# =====================================================================
# 第 1.4 章：KV 缓存瘦身
# =====================================================================
if want("kv"):
    print("\n=== 第 1.4 章：MHA / GQA / MQA / MLA ===")
    # region kv-variants
    # 每个变体每层每个 token 要缓存多少个数（元素数，不管精度）：
    #   MHA：2·h·d_h = 256    GQA-2：2·2·d_h = 64    MQA：2·d_h = 32    MLA：d_c + d_h^R = 64 + 8 = 72
    # “小 MHA”是 MQA 论文的那种对照：直接把头数减到 2，让缓存和 GQA-2 一样大。
    # 总参数量用 SwiGLU 隐藏层对齐到 MHA（MQA 论文的做法：缓存省下的参数加回前馈层）。
    KV_VARIANTS = {
        "MHA": Cfg(),
        "GQA-2": Cfg(kv_heads=2),
        "MQA": Cfg(kv_heads=1),
        "MLA": Cfg(mla=True),
        "小 MHA（2 头）": Cfg(heads=2, kv_heads=2),
    }

    def kv_per_token(c):
        return c.mla_dc + c.mla_dr if c.mla else 2 * c.kv_heads * c.head_dim

    target = n_params(LM(KV_VARIANTS["MHA"]))
    for name, c in KV_VARIANTS.items():                   # 调 ffn，让参数量与 MHA 相差不到 0.5%
        best = min(range(200, 700), key=lambda h: abs(n_params(LM(replace(c, ffn=h))) - target))
        KV_VARIANTS[name] = replace(c, ffn=best)
    # endregion kv-variants

    # region kv-results
    kv_rows = {}
    for name, c in KV_VARIANTS.items():
        vals = [run(f"kv-{name}-s{s}", c, s)[1]["val"] for s in SEEDS]
        kv_rows[name] = vals
        diff = [v - m for v, m in zip(vals, kv_rows["MHA"])]                # 同一个种子、同一组 batch 的配对差
        print(f"{name:<12} 每层每 token 缓存 {kv_per_token(c):>3} 个数  参数 {n_params(LM(c)):,}  "
              f"验证损失 {spread(vals)}" + ("" if name == "MHA" else
              f"  比 MHA {mean(diff):+.3f}（{min(diff):+.3f}～{max(diff):+.3f}）"))
    # endregion kv-results

    # region kv-uptrain
    # GQA 论文 §2.1：把训练好的 MHA 转成 GQA，每组的 K、V 投影取组内各头的平均，再用原训练量的 5% 继续训练。
    def convert(mha, kv_heads, how, seed):
        c = replace(KV_VARIANTS["MHA"], kv_heads=kv_heads)
        torch.manual_seed(100 + seed)
        new = LM(c)
        sd = {k: v.clone() for k, v in mha.state_dict().items()}
        g = c.heads // kv_heads
        for i, b in enumerate(new.blocks):
            for w in ("wk", "wv"):
                W = sd[f"blocks.{i}.mix.{w}.weight"].view(c.heads, c.head_dim, c.d)
                if how == "平均":
                    W = W.view(kv_heads, g, c.head_dim, c.d).mean(1)
                elif how == "取第一个头":
                    W = W.view(kv_heads, g, c.head_dim, c.d)[:, 0]
                else:                                               # 随机初始化
                    W = getattr(b.mix, w).weight.detach().view(kv_heads, c.head_dim, c.d)
                sd[f"blocks.{i}.mix.{w}.weight"] = W.reshape(kv_heads * c.head_dim, c.d)
        # 前馈层维度与原 MHA 相同（只换注意力），因此参数比从头训练的 GQA 略少
        new = LM(replace(c, ffn=KV_VARIANTS["MHA"].ffn))
        new.load_state_dict(sd)
        return new

    UP = [0, 30, 60, 120]                                         # 继续训练的步数：原训练量的 0%、5%、10%、20%
    up_rows = {}
    for how, kvh in (("平均", 2), ("取第一个头", 2), ("随机初始化", 2), ("平均", 1), ("不转换，继续训练", 8)):
        label = f"{'MHA' if kvh == 8 else ('GQA-2' if kvh == 2 else 'MQA')}，{how}"
        res = {u: [] for u in UP}
        for s in SEEDS:
            mha, _ = run(f"kv-MHA-s{s}", KV_VARIANTS["MHA"], s)
            for u in UP:
                cfg_u = replace(KV_VARIANTS["MHA"], kv_heads=kvh)
                def fn(u=u, s=s, mha=mha):
                    m = convert(mha, kvh, how, s) if kvh != 8 else run(f"kv-MHA-s{s}", KV_VARIANTS["MHA"], s)[0]
                    if u:
                        m, _ = train(cfg_u, s, steps=u, lr=1e-3, init=m, start=STEPS)
                    return m, {"val": evaluate(m)}
                _, met = cached(f"kv-uptrain-{kvh}-{how}-{u}-s{s}", lambda: LM(replace(cfg_u, ffn=KV_VARIANTS["MHA"].ffn)), fn)
                res[u].append(met["val"])
        up_rows[label] = {u: res[u] for u in UP}
        print(f"{label:<16} " + "  ".join(f"{u:>3} 步 {mean(res[u]):.3f}" for u in UP))
    # endregion kv-uptrain

    # region kv-absorb
    # MLA 的“矩阵吸收”：推理时不必解压出每头的 k^C 和 v，直接拿 query 去和缓存的 c^KV 打分。
    #   q^C·k^C = q^C·(W^UK c) = (W^UKᵀ q^C)·c      → 把 W^UK 并进 query 一侧
    #   W^O·Σ p·v = W^O·Σ p·(W^UV c) = (W^O W^UV)·Σ p·c   → 把 W^UV 并进输出一侧
    mla, _ = run("kv-MLA-s0", KV_VARIANTS["MLA"], 0)
    att = mla.blocks[0].mix
    c = KV_VARIANTS["MLA"]
    x = mla.blocks[0].n1(mla.embed(val_ids[:64][None]))
    with torch.no_grad():
        H, hd, T = c.heads, c.head_dim, 64
        pos = torch.arange(T)
        q = rope(att.wq(x).view(1, T, H, hd + c.mla_dr).transpose(1, 2), pos, c.rope_base, c.mla_dr)
        ckv = att.kv_norm(att.w_dkv(x))[0]                                 # (T, d_c)：真正缓存的东西
        kr = rope(att.w_kr(x)[0], pos, c.rope_base, c.mla_dr)               # (T, d_h^R)：也要缓存
        W_uk = att.w_uk.weight.view(H, hd, c.mla_dc)
        W_uv = att.w_uv.weight.view(H, hd, c.mla_dc)
        # 做法一：解压出每头的 k^C、v（训练时的写法）
        k_full = torch.cat([torch.einsum("hdc,tc->htd", W_uk, ckv), kr.expand(H, T, c.mla_dr)], -1)
        s1 = q[0] @ k_full.transpose(-1, -2)
        # 做法二：吸收。query 的内容部分先乘 W^UKᵀ，变成 d_c 维，直接和 c^KV 打分
        q_abs = torch.einsum("htd,hdc->htc", q[0, ..., :hd], W_uk)
        s2 = q_abs @ ckv.T + q[0, ..., hd:] @ kr.T
        mask = torch.tril(torch.ones(T, T, dtype=torch.bool))
        p = torch.softmax((s1 / math.sqrt(hd + c.mla_dr)).masked_fill(~mask, float("-inf")), -1)
        o1 = att.wo((p @ torch.einsum("hdc,tc->htd", W_uv, ckv)).transpose(0, 1).reshape(T, H * hd))
        W_o = att.wo.weight.view(c.d, H, hd)
        o2 = torch.einsum("ehd,hdc,htc->te", W_o, W_uv, p @ ckv)
    print(f"MLA 吸收前后：注意力分数最大差 {(s1 - s2).abs().max():.1e}，输出最大差 {(o1 - o2).abs().max():.1e}；"
          f"每个 token 只需缓存 {c.mla_dc} + {c.mla_dr} = {c.mla_dc + c.mla_dr} 个数")
    # endregion kv-absorb

    # region kv-real
    # 真实模型每个 token 的 KV 缓存（BF16，全部注意力层），以及逐 token 解码时注意力的算术强度：
    # 每从显存读 1 字节 KV，做多少次运算。H100 SXM 的“拐点”约为 989 TFLOPS ÷ 3.35 TB/s ≈ 295 FLOPs/字节，
    # 低于它就受显存带宽限制。参数来自各模型官方 config.json。
    def gqa(name, layers, h, kvh, hd):
        kv = 2 * kvh * hd * layers * 2
        flops = 4 * h * hd                                     # 每个 key：打分 2·hd，加权求和 2·hd，h 个 query 头
        byts = 2 * kvh * hd * 2
        return name, kv, flops / byts

    def mla_(name, layers, h, dc, dr):
        kv = (dc + dr) * layers * 2
        flops = h * (2 * (dc + dr) + 2 * dc)                   # 吸收后每个 query 头对 576 维打分、对 512 维加权求和
        byts = (dc + dr) * 2
        return name, kv, flops / byts

    REAL = [gqa("Llama 2 70B（GQA-8）", 80, 64, 8, 128), gqa("Llama 3.1 405B（GQA-8）", 126, 128, 8, 128),
            gqa("Qwen2.5 72B（GQA-8）", 80, 64, 8, 128), gqa("Qwen3 235B-A22B（GQA-4）", 94, 64, 4, 128),
            gqa("假想：Llama 3.1 405B 用 MHA", 126, 128, 128, 128),
            mla_("DeepSeek-V3（MLA，128 头）", 61, 128, 512, 64), mla_("Kimi K2（MLA，64 头）", 61, 64, 512, 64)]
    for name, kv, ai in REAL:
        print(f"{name:<30} 每 token KV {kv / 1000:8.1f} KB   解码时算术强度 {ai:6.1f} FLOPs/字节")
    # endregion kv-real
    export("kv", {"rows": kv_rows, "cache": {n: kv_per_token(c) for n, c in KV_VARIANTS.items()},
                  "uptrain": up_rows, "real": REAL})


# =====================================================================
# 第 1.5 章：位置编码与长上下文
# =====================================================================
if want("rope"):
    print("\n=== 第 1.5 章：RoPE 与 YaRN ===")
    # region rope-decay
    # RoFormer §3.4.3：用 Abel 变换得到 |Σ h_i e^{i(m-n)θ_i}| ≤ max|h_{i+1}-h_i| · Σ|S_j|，
    # 论文图 2 画的是“相对上界” (1/(d/2))·Σ_j |S_j|，它随距离衰减。但这只是上界里与内容无关的那个因子。
    d = 128
    theta = 10000 ** (-torch.arange(0, d, 2, dtype=torch.float64) / d)
    dist = torch.tensor([0, 1, 4, 16, 64, 256, 1024, 4096], dtype=torch.float64)
    ang = dist[:, None] * theta                                          # (距离, d/2)
    S = torch.cumsum(torch.exp(1j * ang), -1)                            # S_j = Σ_{i<j} e^{i·距离·θ_i}
    bound = S.abs().mean(-1)
    ones = torch.cos(ang).sum(-1) * 2 / d                                # q = k = 全 1 向量时的 qᵀR k（归一化）
    g = torch.Generator().manual_seed(0)
    q, k = torch.randn(20000, d, generator=g, dtype=torch.float64), torch.randn(20000, d, generator=g, dtype=torch.float64)
    def rot(x, m):
        a = m * theta
        x1, x2 = x[:, 0::2], x[:, 1::2]
        return torch.stack([x1 * a.cos() - x2 * a.sin(), x1 * a.sin() + x2 * a.cos()], -1).flatten(1)
    for i, m in enumerate(dist.tolist()):
        dots = (q * rot(k, m)).sum(-1) / d                               # 高斯随机 q、k，距离 m
        print(f"距离 {int(m):>5}：论文的相对上界 {bound[i]:6.2f}   q=k=全 1 时 {ones[i]:+.3f}   "
              f"高斯随机 q、k：均值 {dots.mean():+.3f}，标准差 {dots.std():.3f}")
    # endregion rope-decay

    # region rope-models
    # 训练用的模型：4 个头、每头 32 维（16 对频率），上下文 64；之后不再训练，直接拿到 128、256、512 上评估。
    ROPE_CFG = Cfg(heads=4, head_dim=32, kv_heads=4)
    L_TRAIN = 64
    rope_models = [run(f"rope-L64-s{s}", ROPE_CFG, s, context=L_TRAIN)[0] for s in SEEDS]
    for s, m in zip(SEEDS, rope_models):
        print(f"种子 {s}：上下文 {L_TRAIN} 上的验证损失 {evaluate(m, L_TRAIN):.3f}")
    # endregion rope-models

    # region rope-usage
    # Barbero 等（2024）：训练好的模型主要用哪些频率？看每对频率上 q、k 的范数乘积（不同位置、各层平均）。
    m = rope_models[0]
    usage = torch.zeros(16)
    with torch.no_grad():
        x = m.embed(val_ids[:2048].view(32, 64))
        for b in m.blocks:
            h = b.n1(x)
            q, k, _ = b.mix.project(h)
            qn = q.view(*q.shape[:-1], 16, 2).norm(dim=-1).mean((0, 1, 2))
            kn = k.view(*k.shape[:-1], 16, 2).norm(dim=-1).mean((0, 1, 2))
            usage += qn * kn
            x = b(x)
    usage /= usage.sum()
    turns = L_TRAIN * 10000 ** (-torch.arange(0, 32, 2) / 32) / (2 * math.pi)
    print("频率对     " + " ".join(f"{i:>5}" for i in range(0, 16, 3)))
    print("64 字内转几圈 " + " ".join(f"{turns[i]:5.2f}" for i in range(0, 16, 3)))
    print("能量占比     " + " ".join(f"{usage[i]:5.1%}" for i in range(0, 16, 3)))
    print(f"转不满一圈的 {int((turns < 1).sum())} 对频率占全部能量的 {usage[turns < 1].sum():.0%}")
    # endregion rope-usage

    # region rope-methods
    def inv_for(method, s, dims=32, base=10000.0):
        inv = base ** (-torch.arange(0, dims, 2, dtype=torch.float32) / dims)
        alpha, beta = (1.0, 32.0) if "β=32" in method else (1.0, 4.0)
        if method == "直接外推":
            return inv
        if method == "位置插值（PI）":
            return inv / s
        if method == "NTK-aware":
            return (base * s ** (dims / (dims - 2))) ** (-torch.arange(0, dims, 2, dtype=torch.float32) / dims)
        r = L_TRAIN * inv / (2 * math.pi)                                # 训练长度内转了几圈
        gamma = ((r - alpha) / (beta - alpha)).clamp(0, 1)               # YaRN 式 (11)：<α 圈全插值，>β 圈不动
        return (1 - gamma) * inv / s + gamma * inv

    def long_loss(model, method, s, sqrt_inv_t=1.0):
        ROPE_EVAL["inv"], ROPE_EVAL["logit_scale"] = inv_for(method, s), sqrt_inv_t ** 2
        try:
            return evaluate(model, L_TRAIN * s)
        finally:
            ROPE_EVAL["inv"], ROPE_EVAL["logit_scale"] = None, 1.0

    SCALES = [2, 4, 8]
    # 论文的 α=1、β=32 是按 LLaMA（训练长度 2048、最快的一对频率转约 326 圈）挑的；这里训练长度只有 64，
    # 最快的一对只转约 10 圈，β=32 会让所有频率都被插值。β=4 让最快的两对保持不动，比例上接近论文的设定。
    methods = ["直接外推", "位置插值（PI）", "NTK-aware", "NTK-by-parts（β=32）", "NTK-by-parts（β=4）"]
    rope_tab = {}
    for meth in methods:
        rope_tab[meth] = [mean([long_loss(mm, meth, s) for mm in rope_models]) for s in SCALES]
        print(f"{meth:<18} " + "  ".join(f"上下文 {L_TRAIN * s:>3}：{v:.3f}" for s, v in zip(SCALES, rope_tab[meth])))
    # endregion rope-methods

    # region rope-temperature
    # YaRN §3.3 的温度：在 NTK-by-parts（β=4）上给分数乘 1/t，对每个扩展倍数 s 找验证损失最低的 √(1/t)，
    # 论文在 LLaMA 7B–65B 上不经微调这样找最优点，再拟合出 √(1/t) = 0.1·ln s + 1。
    GRID = [0.56 + 0.04 * i for i in range(22)]                         # √(1/t) 从 0.56 到 1.40
    best, temp_curves = [], {}
    for s in SCALES:
        curve = [mean([long_loss(mm, "NTK-by-parts（β=4）", s, g_) for mm in rope_models]) for g_ in GRID]
        i = min(range(len(GRID)), key=curve.__getitem__)
        best.append(GRID[i])
        temp_curves[s] = curve
        print(f"s = {s}：最好的 √(1/t) = {GRID[i]:.2f}，损失 {curve[i]:.3f}（不加温度 {curve[11]:.3f}）"
              f"；论文公式给 {0.1 * math.log(s) + 1:.2f}，对应损失 "
              f"{mean([long_loss(mm, 'NTK-by-parts（β=4）', s, 0.1 * math.log(s) + 1) for mm in rope_models]):.3f}")
    # endregion rope-temperature


    # region rope-entropy
    # YaRN 加温度的理由：上下文变长，每行要分摊注意力的 key 变多，熵会变大，所以要把分数调尖。
    # 在我们的模型上直接量：每个位置的注意力熵（各层各头平均），按“前面有多少个 key”分组。
    def entropies(model, method, s):
        ROPE_EVAL["inv"] = inv_for(method, s) if method else None
        atts = [b.mix for b in model.blocks]
        for a_ in atts:
            a_.capture = []
        with torch.no_grad():
            model(val_ids[:L_TRAIN * s * 8].view(8, L_TRAIN * s))
        ROPE_EVAL["inv"] = None
        ent = 0
        for a_ in atts:
            p_ = torch.cat(a_.capture)                                     # (B, H, T, T)
            ent = ent + (-(p_ * p_.clamp_min(1e-12).log()).sum(-1)).mean((0, 1)) / len(atts)
            a_.capture = None
        return ent                                                        # 每个位置的平均熵

    e64 = entropies(rope_models[0], None, 1)
    e512 = entropies(rope_models[0], "NTK-by-parts（β=4）", 8)
    print(f"上下文 64（训练长度）：位置 48–63 的平均熵 {e64[48:].mean():.2f}；均匀分布时为 {math.log(56):.2f}")
    print(f"上下文 512（β=4，不加温度）：位置 48–63 {e512[48:64].mean():.2f}，位置 448–511 {e512[448:].mean():.2f}；"
          f"均匀分布时为 {math.log(480):.2f}")
    # endregion rope-entropy
    export("rope", {"base": mean([evaluate(mm, L_TRAIN) for mm in rope_models]), "methods": rope_tab, "scales": SCALES, "best_t": best, "grid": GRID, "temp_curves": temp_curves,
                    "usage": usage.tolist(), "turns": turns.tolist()})


# =====================================================================
# 第 1.6 章：注意力汇聚与门控
# =====================================================================
if want("sink"):
    print("\n=== 第 1.6 章：注意力汇聚、汇聚分数、输出门 ===")
    # region sink-variants
    # 第二份数据：同样的诗，去掉所有标点和 <bos>，只剩一串汉字。第 2 节会看到，汇聚落在哪里取决于数据里有没有
    # “稳定出现、本身没什么信息”的 token；去掉它们，模型只剩“窗口里的第一个位置”可以用。
    import unicodedata
    PUNCT = torch.tensor([i for ch, i in stoi.items() if unicodedata.category(ch).startswith("P")] + [0])
    def strip(ids):
        return ids[~torch.isin(ids, PUNCT)]
    STREAMS = {"诗": (train_ids, val_ids), "去标点": (strip(train_ids), strip(val_ids))}

    def use(stream):
        global train_ids, val_ids
        train_ids, val_ids = STREAMS[stream]

    # 注意力的三种写法，只差一处：
    #   普通 softmax           —— 基线（就是第 1.4 章的 MHA，直接复用那三次训练）
    #   汇聚分数（gpt-oss）     —— 每个头一个可学习的分数，只进 softmax 的分母（“谁都不看”的出口）
    #   输出门（G1）            —— Qiu 等：SDPA 输出逐元素乘 sigmoid(W_g x)，每个头每一维各自开关
    # 门多出 d×d 个参数，用前馈层隐藏维度把总参数量对齐。
    SINK_VARIANTS = {"普通 softmax": Cfg(), "汇聚分数（gpt-oss）": Cfg(sink_logit=True), "输出门（G1）": Cfg(gate=True)}
    tgt = n_params(LM(Cfg()))
    SINK_VARIANTS["输出门（G1）"] = replace(SINK_VARIANTS["输出门（G1）"], ffn=min(
        range(200, 400), key=lambda h: abs(n_params(LM(Cfg(gate=True, ffn=h))) - tgt)))

    def sink_run(name, stream, s):
        key = f"kv-MHA-s{s}" if (name, stream) == ("普通 softmax", "诗") else f"sink-{stream}-{name}-s{s}"
        use(stream)
        try:
            return run(key, SINK_VARIANTS[name], s)
        finally:
            use("诗")
    # endregion sink-variants

    # region sink-measure
    @torch.no_grad()
    def sink_stats(model, stream):
        """在验证集的 128 字窗口上，位置 ≥ 16 的 query 把注意力分给了谁（第 2 层起，各层各头平均）：
        首位 —— 窗口里第一个真实 token；“。”与 <bos> —— 句号和每首诗开头的标记；
        额外 —— 汇聚 token 或汇聚分数拿走的部分。M-Act：每层残差流绝对值的最大值，对层取平均。"""
        use(stream)
        model.eval()
        x = val_ids[:16 * CONTEXT].view(16, CONTEXT)
        atts = [b.mix for b in model.blocks]
        for a_ in atts:
            a_.capture = []
        for b in model.blocks:
            b.resid = []
        model(x)
        off = 1 if model.c.sink_token else 0
        delim = (x == stoi["。"]) | (x == 0)
        first, dl, extra = [], [], []
        for a_ in atts[1:]:
            p_ = a_.capture[0][:, :, 16 + off:]                          # (B, H, Tq, Tk)
            real = p_[..., off:]
            first.append(real[..., 0].mean().item())
            dl.append((real * delim[:, None, None, :]).sum(-1).mean().item())
            extra.append((p_[..., 0].mean() if off else 1 - p_.sum(-1).mean()).item())
        mact = mean([b.resid[0] for b in model.blocks])
        for a_ in atts:
            a_.capture = None
        for b in model.blocks:
            b.resid = None
        model.train()
        use("诗")
        return mean(first), mean(dl), mean(extra), mact

    sink_rows = {}
    for stream, names in (("诗", list(SINK_VARIANTS)), ("去标点", ["普通 softmax"])):
        for name in names:
            res = []
            for s in SEEDS:
                m, met = sink_run(name, stream, s)
                res.append((met["val"], *sink_stats(m, stream)))
            sink_rows[f"{stream}|{name}"] = res
            c_ = list(zip(*res))
            print(f"[{stream}] {name:<12} 验证损失 {spread(c_[0])}  首位 {mean(c_[1]):5.1%}  “。”与<bos> {mean(c_[2]):5.1%}"
                  f"  额外 {mean(c_[3]):5.1%}  M-Act {mean(c_[4]):5.1f}")
    share = ((val_ids[:16 * CONTEXT] == stoi["。"]) | (val_ids[:16 * CONTEXT] == 0)).float().mean()
    print(f"（参照：验证集里“。”与 <bos> 占全部字的 {share:.1%}）")
    # endregion sink-measure

    export("sink", {"rows": sink_rows})


# =====================================================================
# 第 1.7 章：线性注意力与状态空间
# =====================================================================
if want("linear"):
    print("\n=== 第 1.7 章：线性注意力、Mamba-2、DeltaNet、Gated DeltaNet ===")
    # region linear-duality
    # 同一个层，三种算法：逐步递推（RNN 式）、一次算整张 T×T 的带掩码矩阵（注意力式）、分块（Mamba-2 §6）。
    def chunked(mix, q, k, v, beta, log_a, Q=16):
        """Mamba-2 §6 的分块算法（这里只写 M、N 两种，没有 delta 项）：块内用二次形式，块间只传一个 d_v×d_k 的状态。"""
        B, H, T, dk = q.shape
        S = torch.zeros(B, H, v.shape[-1], dk, dtype=q.dtype)
        outs = []
        for s0 in range(0, T, Q):
            qc, kc, vc, la = q[:, :, s0:s0 + Q], k[:, :, s0:s0 + Q], v[:, :, s0:s0 + Q], log_a[:, :, s0:s0 + Q]
            cum = torch.cumsum(la, -1)
            intra = mix.parallel(qc, kc, vc, beta[:, :, s0:s0 + Q], la)                 # 块内：注意力式
            inter = torch.exp(cum)[..., None] * (qc @ S.transpose(-1, -2))               # 块间：读上一块留下的状态
            outs.append(intra + inter)
            w = torch.exp(cum[..., -1:] - cum)[..., None]                                # 块内每个位置到块尾的衰减
            S = torch.exp(cum[..., -1])[..., None, None] * S + (vc * w).transpose(-1, -2) @ kc
        return torch.cat(outs, 2)

    torch.manual_seed(0)
    x = torch.randn(2, 64, 128, dtype=torch.float64)
    for kind in "NMDG":
        mix = LinearMixer(Cfg(conv=True), kind).double()
        with torch.no_grad():
            mix.A_log.fill_(0.5)
            g = mix.gates(x)
            par, rec = mix.parallel(*g), mix.recurrent(*g)
            line = f"{kind}：并行 vs 递推 最大差 {(par - rec).abs().max():.1e}"
            if kind in "NM":
                line += f"；分块 vs 递推 {(chunked(mix, *g) - rec).abs().max():.1e}"
        print(line)
    # endregion linear-duality

    # region linear-capacity
    # 不训练，直接考“状态”本身：往一个 32×32 的矩阵里依次写 n 对随机的（键，值），键、值都是 32 维单位向量；
    # 写完逐个用键去查，看取回的向量离哪个值最近。这正是 Schlag 等 §4.1 的容量论证：d_k 维的键最多只有 d_k 个互相正交。
    def write(rule, keys, vals, alpha=0.95):
        S = torch.zeros(vals.shape[1], keys.shape[1], dtype=torch.float64)
        for k_, v_ in zip(keys, vals):
            if rule in ("衰减", "门控 delta"):
                S = alpha * S
            if rule in ("delta", "门控 delta"):
                S = S + torch.outer(v_ - S @ k_, k_)                          # β = 1：先擦掉 k 方向上的旧值
            else:
                S = S + torch.outer(v_, k_)
        return S

    def recall(rule, n, trials=40, d=32):
        g = torch.Generator().manual_seed(n)
        hits = 0
        for _ in range(trials):
            keys = F.normalize(torch.randn(n, d, generator=g, dtype=torch.float64), dim=-1)
            vals = F.normalize(torch.randn(n, d, generator=g, dtype=torch.float64), dim=-1)
            if rule == "softmax（KV 缓存）":
                got = torch.softmax(8 * keys @ keys.T, -1) @ vals                # 什么都不压缩，全部留着
            else:
                got = (write(rule, keys, vals) @ keys.T).T
            hits += ((got @ vals.T).argmax(-1) == torch.arange(n)).sum().item()
        return hits / (trials * n)

    NS = [8, 16, 24, 32, 48, 64, 96]
    RULES = ["softmax（KV 缓存）", "线性（求和）", "衰减", "delta", "门控 delta"]
    cap = {r: [recall(r, n) for n in NS] for r in RULES}
    print("取回正确的比例      " + " ".join(f"{n:>5}" for n in NS) + "   ← 写入的对数")
    for r in RULES:
        print(f"{r:<14} " + " ".join(f"{a:5.0%}" for a in cap[r]))
    # endregion linear-capacity

    # region linear-overwrite
    # 同一个键先后写两个不同的值，查询时应当得到新值。求和规则把两个值叠在一起，delta 规则先擦后写。
    g = torch.Generator().manual_seed(7)
    over = {}
    for rule in ("线性（求和）", "delta"):
        ok = 0
        for _ in range(200):
            keys = F.normalize(torch.randn(16, 32, generator=g, dtype=torch.float64), dim=-1)
            vals = F.normalize(torch.randn(24, 32, generator=g, dtype=torch.float64), dim=-1)
            seq_k = torch.cat([keys, keys[:8]])                               # 前 8 个键在后面又各写了一次新值
            S = write(rule, seq_k, vals)
            got = (S @ keys[:8].T).T
            new_, old_ = (got * vals[16:]).sum(-1), (got * vals[:8]).sum(-1)
            ok += (new_ > old_ + 0.5).sum().item()                            # 新值明显压过旧值
        over[rule] = ok / (200 * 8)
        print(f"{rule}：改写后查询，取回的主要是新值的比例 {over[rule]:.0%}")
    # endregion linear-overwrite

    # region linear-lm
    # 用这几种层搭 4 层的唐诗语言模型（与第 1.4 章同样的训练），看验证损失；完整注意力也带同样的短卷积。
    lm_rows = {}
    for kind, name in (("A", "完整注意力"), ("N", "线性注意力"), ("M", "Mamba-2 式衰减"), ("D", "DeltaNet"),
                       ("G", "Gated DeltaNet")):
        c = Cfg(pattern=kind * 4, conv=True)
        vals_ = [run(f"lin-lm-{kind}-s{s}", c, s)[1]["val"] for s in SEEDS]
        lm_rows[name] = vals_
        print(f"{name:<14} 参数 {n_params(LM(c)):,}  验证损失 {spread(vals_)}")
    # endregion linear-lm
    export("linear", {"capacity": cap, "ns": NS, "overwrite": over, "lm": lm_rows})


# =====================================================================
# 第 1.8 章：可训练稀疏注意力
# =====================================================================
if want("sparse"):
    print("\n=== 第 1.8 章：top-k、块选择、DSA 式索引器 ===")
    # region sparse-budget
    # NSA 表 4：解码时每个 query 最多读 ⌊(s−l)/d⌋ 个压缩块 + n·l′ 个被选中的 token + w 个最近的 token。
    l, d_, n_, l2, w = 32, 16, 16, 64, 512
    for s_ in (8192, 16384, 32768, 65536):
        loaded = (s_ - l) // d_ + n_ * l2 + w
        print(f"上下文 {s_:>6}：NSA 读 {loaded:>5} 个 token，全注意力读 {s_:>6} 个，按读取量估计的加速 {s_ / loaded:4.1f} 倍")
    # DeepSeek-V3.2（DSA）在 128K 位置上生成一个 token 的注意力运算量（每层，乘加记 2 次）：
    # 主注意力：MLA 吸收后 128 头，每个 key 打分 576 维、加权求和 512 维；索引器：64 头 × 128 维，只算一个 ReLU 分数。
    L_ = 131072
    main_dense = 128 * (576 + 512) * 2 * L_
    main_sparse = 128 * (576 + 512) * 2 * 2048
    indexer = 64 * 128 * 2 * L_
    print(f"128K 位置：稠密主注意力 {main_dense / 1e9:5.1f} GFLOPs；DSA 主注意力（top-2048）{main_sparse / 1e9:4.2f}，"
          f"索引器 {indexer / 1e9:4.2f}（仍随长度平方增长，论文用 FP8 算）")
    # endregion sparse-budget

    # region sparse-select
    def topk_keep(score, keep, k):
        """score：(B, H 或 1, T, T)；在 keep 允许的 key 里每行留分数最高的 k 个。"""
        s_ = score.masked_fill(~keep, float("-inf"))
        idx = s_.topk(min(k, s_.shape[-1]), -1).indices
        return keep & torch.zeros_like(s_, dtype=torch.bool).scatter(-1, idx, True)

    def rot(att, q, k):
        T = q.shape[2]
        return rope(q, torch.arange(T), att.c.rope_base, att.rope_dims), rope(k, torch.arange(T), att.c.rope_base, att.rope_dims)

    def sel_window(k):
        def f(att, x, q, kk, keep):
            pos = torch.arange(q.shape[2])
            return keep & (pos[:, None] - pos[None, :] < k)
        return f

    def sel_oracle(k, shared):
        """真实分数的 top-k：每个头各选（Quest 式，GQA 下读的是各头选择的并集），或各头共用一份（NSA、DSA 的要求）。"""
        def f(att, x, q, kk, keep):
            qr, kr = rot(att, q, kk)
            p = torch.softmax((qr @ kr.transpose(-1, -2)).masked_fill(~keep, float("-inf")), -1)
            return topk_keep(p.sum(1, keepdim=True) if shared else p, keep, k)
        return f

    def sel_block(k, B_=8):
        """MoBA / NSA 的选择分支：每 B_ 个 key 求平均当作一个“压缩 key”，用它打分选块；当前所在的块总是保留。"""
        def f(att, x, q, kk, keep):
            qr, kr = rot(att, q, kk)
            T = q.shape[2]
            kb = kr.view(*kr.shape[:2], T // B_, B_, -1).mean(3)                # (B, H, T/B_, d)
            sb = torch.softmax(qr @ kb.transpose(-1, -2), -1).sum(1, keepdim=True)   # 各头加起来，共用一份
            blk = torch.arange(T) // B_
            causal_blk = torch.arange(T // B_)
            sb = sb.masked_fill(causal_blk[None, None, None, :] > blk[None, None, :, None], float("-inf"))
            sb = sb.masked_fill(causal_blk[None, None, None, :] == blk[None, None, :, None], float("inf"))
            chosen = torch.zeros_like(sb, dtype=torch.bool).scatter(-1, sb.topk(max(1, k // B_), -1).indices, True)
            chosen = chosen & (sb > float("-inf"))
            return keep & chosen.repeat_interleave(B_, -1)
        return f
    # endregion sparse-select

    # region sparse-indexer
    class Indexer(nn.Module):
        """DSA 的“闪电索引器”（V3.2 式 (1)）：I[t,s] = Σ_j w[t,j] · ReLU(q[t,j]·k[s])。
        只有一个所有头共用的 key；这里 4 个头、每头 16 维，比主注意力（8 头 × 16 维，还有 v 和输出投影）小得多。"""

        def __init__(self, d=128, heads=4, dim=16):
            super().__init__()
            self.heads, self.dim = heads, dim
            self.wq, self.wk, self.ww = nn.Linear(d, heads * dim, bias=False), nn.Linear(d, dim, bias=False), nn.Linear(d, heads, bias=False)

        def forward(self, h):
            B, T, _ = h.shape
            pos = torch.arange(T)
            q = rope(self.wq(h).view(B, T, self.heads, self.dim).transpose(1, 2), pos, 10000.0, self.dim)
            k = rope(self.wk(h), pos, 10000.0, self.dim)
            return (self.ww(h).transpose(1, 2)[..., None] * F.relu(q @ k[:, None].transpose(-1, -2))).sum(1, keepdim=True)

    class WithIndexer(nn.Module):
        def __init__(self, c):
            super().__init__()
            self.lm = LM(c)
            self.idx = nn.ModuleList(Indexer() for _ in c.pattern)

    def sel_indexer(ix, k):
        def f(att, x, q, kk, keep):
            return topk_keep(ix(x.detach()), keep, k)
        return f

    def layer_targets(lm, x_ids):
        """每一层的输入 h 和稠密注意力分布（各头相加再归一化，V3.2 式 (3) 的目标）。"""
        hs, ps = [], []
        x = lm.embed(x_ids)
        for b in lm.blocks:
            h = b.n1(x)
            b.mix.capture = []
            x = b(x)
            p = b.mix.capture[0].sum(1, keepdim=True)
            b.mix.capture = None
            hs.append(h.detach())
            ps.append((p / p.sum(-1, keepdim=True)).detach())
        return hs, ps

    def kl_loss(ix, h, p, keep):
        logit = ix(h).masked_fill(~keep, float("-inf"))
        logq = torch.log_softmax(logit, -1)
        return -(p * logq.masked_fill(~keep, 0)).sum(-1).mean()            # KL(p‖q) 去掉与 q 无关的常数

    def warmup_indexer(seed, steps=300):
        """第一阶段（稠密热身）：主模型冻结，只训练索引器去拟合稠密注意力的分布。"""
        def fn():
            base = run(f"kv-MHA-s{seed}", Cfg(), seed)[0]
            m = WithIndexer(Cfg())
            m.lm.load_state_dict(base.state_dict())
            opt = torch.optim.AdamW(m.idx.parameters(), lr=1e-3)
            s0, _ = resume(m, opt)
            causal = torch.tril(torch.ones(CONTEXT, CONTEXT, dtype=torch.bool))
            for s_ in range(s0, steps):
                pause(m, opt, s_, [])
                x, _ = batch(STEPS + 200 + s_)
                with torch.no_grad():
                    hs, ps = layer_targets(m.lm, x)
                loss = sum(kl_loss(ix, h, p, causal) for ix, h, p in zip(m.idx, hs, ps))
                opt.zero_grad(set_to_none=True)
                loss.backward()
                opt.step()
            return m, {}
        return cached(f"dsa-warm-s{seed}", lambda: WithIndexer(Cfg()), fn)[0]
    # endregion sparse-indexer

    # region sparse-eval
    def eval_with(lm, make):
        for i, b in enumerate(lm.blocks):
            b.mix.select = make(i)
        try:
            return evaluate(lm)
        finally:
            for b in lm.blocks:
                b.mix.select = None

    BUDGETS = [8, 16, 32]
    sp_rows = {}
    for s in SEEDS:
        w = warmup_indexer(s)
        lm = w.lm
        row = {"稠密": evaluate(lm)}
        for kk in BUDGETS:
            row[f"窗口|{kk}"] = eval_with(lm, lambda i: sel_window(kk))
            row[f"精确 top-k（每头各选）|{kk}"] = eval_with(lm, lambda i: sel_oracle(kk, False))
            row[f"精确 top-k（各头共用）|{kk}"] = eval_with(lm, lambda i: sel_oracle(kk, True))
            row[f"块选择（8 个一块）|{kk}"] = eval_with(lm, lambda i: sel_block(kk))
            row[f"DSA 索引器|{kk}"] = eval_with(lm, lambda i: sel_indexer(w.idx[i], kk))
        for k_, v_ in row.items():
            sp_rows.setdefault(k_, []).append(v_)
    print(f"稠密注意力（128 个 key 全看）：{spread(sp_rows['稠密'])}")
    for name in ("窗口", "精确 top-k（每头各选）", "精确 top-k（各头共用）", "块选择（8 个一块）", "DSA 索引器"):
        print(f"{name:<16} " + "  ".join(f"k={kk:>2}：{mean(sp_rows[f'{name}|{kk}']):.3f}" for kk in BUDGETS))
    # endregion sparse-eval

    # region sparse-train
    # 第二阶段（稀疏训练）：打开 top-k 选择，主模型用语言模型损失、索引器用“只在选中集合上”的 KL（V3.2 式 (4)）各自训练，
    # 索引器的输入从计算图里断开。对照组：同样步数、同样学习率的稠密继续训练。
    K_SP, SP_STEPS = 16, 150

    def sparse_stage(seed, sparse=True):
        def fn():
            m = WithIndexer(Cfg())
            m.load_state_dict(warmup_indexer(seed).state_dict())
            opt = torch.optim.AdamW([{"params": m.lm.parameters(), "lr": 3e-4},
                                     {"params": m.idx.parameters(), "lr": 1e-3}], weight_decay=0.0)
            s0, _ = resume(m, opt)
            causal = torch.tril(torch.ones(CONTEXT, CONTEXT, dtype=torch.bool))
            for s_ in range(s0, SP_STEPS):
                pause(m, opt, s_, [])
                x, y = batch(STEPS + 600 + s_)
                if sparse:
                    with torch.no_grad():
                        hs, ps = layer_targets(m.lm, x)
                    for i, b in enumerate(m.lm.blocks):
                        b.mix.select = sel_indexer(m.idx[i], K_SP)
                loss = F.cross_entropy(m.lm(x).flatten(0, 1), y.flatten())
                for b in m.lm.blocks:
                    b.mix.select = None
                if sparse:
                    for ix, h, p in zip(m.idx, hs, ps):
                        sel = topk_keep(ix(h).detach(), causal, K_SP)
                        loss = loss + kl_loss(ix, h, (p * sel) / (p * sel).sum(-1, keepdim=True), sel)
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
                opt.step()
            return m, {}
        return cached(f"dsa-{'sparse' if sparse else 'dense'}-s{seed}", lambda: WithIndexer(Cfg()), fn)[0]

    st_rows = {"稠密继续训练，稠密评估": [], f"稀疏训练（top-{K_SP}），稀疏评估": [], f"稀疏训练（top-{K_SP}），稠密评估": []}
    for s in SEEDS:
        dn, sp = sparse_stage(s, False), sparse_stage(s, True)
        st_rows["稠密继续训练，稠密评估"].append(evaluate(dn.lm))
        st_rows[f"稀疏训练（top-{K_SP}），稀疏评估"].append(eval_with(sp.lm, lambda i: sel_indexer(sp.idx[i], K_SP)))
        st_rows[f"稀疏训练（top-{K_SP}），稠密评估"].append(evaluate(sp.lm))
    before = mean(sp_rows[f"DSA 索引器|{K_SP}"])
    print(f"热身后、稀疏训练前（索引器 top-{K_SP}）：{before:.3f}")
    for k_, v_ in st_rows.items():
        print(f"{k_:<24} {spread(v_)}")
    # endregion sparse-train
    export("sparse", {"rows": sp_rows, "budgets": BUDGETS, "stage2": st_rows, "k": K_SP})


# =====================================================================
# 第 1.9 章：混合架构
# =====================================================================
if want("hybrid"):
    print("\n=== 第 1.9 章：线性层、滑动窗口与完整注意力的搭配 ===")
    # region hybrid-lm
    # 4 层唐诗语言模型：A = 完整注意力，G = Gated DeltaNet，S = 32 个字的滑动窗口注意力；都带短卷积。
    # AAAA、GGGG 复用第 1.7 章的训练。
    PATTERNS = ["AAAA", "GGGG", "GGGA", "GAGG", "AGGG", "SSSA", "SSSS"]
    hy_lm = {}
    for pat in PATTERNS:
        key = {"AAAA": "lin-lm-A", "GGGG": "lin-lm-G"}.get(pat, f"hy-lm-{pat}")
        hy_lm[pat] = [run(f"{key}-s{s}", Cfg(pattern=pat, conv=True), s)[1]["val"] for s in SEEDS]
        print(f"{pat}  验证损失 {spread(hy_lm[pat])}")
    # endregion hybrid-lm

    # region hybrid-mqar
    # 2 层的联想回忆（第 1.7 章的任务）：两层都是线性层、两层都是滑动窗口，或者把其中一层换成完整注意力。
    hy_mq = {}
    for pat in ["AA", "GG", "GA", "AG", "SS", "SA"]:
        accs = [run_mqar(f"mqar-{pat}-s{s}", Cfg(pattern=pat, conv=True), s)[1] for s in SEEDS[:2]]
        hy_mq[pat] = {n: mean([a[n] for a in accs]) for n in accs[0]}
        print(f"{pat}  " + "  ".join(f"{n:>2} 对 {v:5.1%}" for n, v in hy_mq[pat].items()))
    # endregion hybrid-mqar

    # region hybrid-memory
    # 每条序列的“记忆”有多大（元素数）：完整注意力层存 2·KV头数·头维度·L，滑动窗口层最多存 W 个 token，
    # 线性层只存一个固定的状态。用 Qwen3-Next-80B-A3B 的配置（48 层 = 12 ×（3 层 Gated DeltaNet + 1 层门控注意力））。
    def memory(L, full_layers, lin_layers, kvh=2, hd=256, lin_state=32 * 128 * 128):
        return full_layers * 2 * kvh * hd * L + lin_layers * lin_state

    for L in (4096, 32768, 262144):
        hyb, full = memory(L, 12, 36), memory(L, 48, 0)
        print(f"上下文 {L:>7,}：混合 {hyb / 1e6:8.1f}M 个数，假如 48 层都是完整注意力 {full / 1e6:8.1f}M，"
              f"混合是后者的 {hyb / full:.1%}")
    # endregion hybrid-memory
    export("hybrid", {"lm": hy_lm, "mqar": hy_mq})


# =====================================================================
# 第 1.6 章（补）：注意力 logit 的数值稳定
# =====================================================================
if want("numerics"):
    print("\n=== 第 1.6 章（补）：学习率调大以后，注意力 logit 会怎样 ===")
    # region numerics
    # 同样的 4 层模型，把峰值学习率从默认的 3e-3 调到 3e-2、1e-1，比较三种做法：不做处理、QK-Norm、软上限 50。
    # 记两件事：验证损失，以及训练结束时注意力 logit 的最大绝对值（软上限之前的值）。
    NUM = {"不做处理": Cfg(), "QK-Norm": Cfg(qk_norm=True), "软上限 50": Cfg(softcap=50.0)}
    LRS = [3e-3, 3e-2, 1e-1]
    num = {}
    for name, c in NUM.items():
        for lr in LRS:
            rows = []
            for s in SEEDS[:2]:
                key = f"kv-MHA-s{s}" if (name == "不做处理" and lr == 3e-3) else f"num-{name}-{lr:g}-s{s}"
                m, met = run(key, c, s, lr=lr)
                rows.append((met["val"], peaks(m)[0]))
            num[f"{name}|{lr:g}"] = rows
            print(f"{name:<7} 学习率 {lr:<6g} 验证损失 {mean([r[0] for r in rows]):.3f}   "
                  f"注意力 logit 最大绝对值 {mean([r[1] for r in rows]):7.1f}")
    # endregion numerics
    export("numerics", num)


# =====================================================================
# 第 1.13 章：前沿变体
# =====================================================================
if want("frontier"):
    print("\n=== 第 1.13 章：差分注意力、sigmoid 注意力、遗忘门注意力 ===")
    # region frontier
    # 同样的 4 层唐诗模型（上下文 128，600 步），只换注意力的写法；另外在 512 的长度上评估（训练时没见过这么长）。
    FRONT = {"softmax（基线，RoPE）": ("kv-MHA", Cfg()),
             "差分注意力（RoPE）": ("fr-diff", Cfg(variant="diff")),
             "sigmoid 注意力（RoPE）": ("fr-sigmoid", Cfg(variant="sigmoid")),
             "softmax，无位置编码": ("fr-nope", Cfg(nope=True)),
             "遗忘门注意力 FoX（无位置编码）": ("fr-fox", Cfg(variant="fox", nope=True))}
    fr = {}
    for name, (key, c) in FRONT.items():
        rows = []
        for s in SEEDS:
            m, met = run(f"{key}-s{s}", c, s)
            lg, rs = peaks(m)
            rows.append({"val": met["val"], "val512": evaluate(m, 512), "params": met["params"], "logit": lg, "resid": rs})
        fr[name] = rows
        print(f"{name:<20} 参数 {rows[0]['params']:,}  验证损失 {spread([r['val'] for r in rows])}  "
              f"长度 512：{mean([r['val512'] for r in rows]):.3f}  "
              f"注意力 logit 最大 {mean([r['logit'] for r in rows]):5.1f}  残差流最大 {mean([r['resid'] for r in rows]):5.1f}")
    # endregion frontier
    export("frontier", fr)


if args.export:
    old = json.loads(args.export.read_text(encoding="utf-8")) if args.export.exists() else {}
    old.update(EXPORT)
    args.export.parent.mkdir(parents=True, exist_ok=True)
    args.export.write_text(json.dumps(old, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", args.export)
