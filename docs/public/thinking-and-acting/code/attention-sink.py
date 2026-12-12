# 第 1.6 章：注意力汇聚与门控——在一个真实的预训练模型上看注意力汇聚
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/attention-sink-gating
#
# 依赖：torch、safetensors、tokenizers、huggingface_hub（pip install torch safetensors tokenizers huggingface_hub）。
# 第一次运行会从 Hugging Face 下载 EleutherAI/pythia-160m（约 330 MB；国内可设 HF_ENDPOINT=https://hf-mirror.com）。
# 4 核 CPU 约 2 分钟。语料是 TinyLLM 的统一唐诗语料（当前目录没有就从网站下载）。
#
# 为什么换成 Pythia：本站 attention-lab.py 的小模型只训练了约 250 万个 token，没有长出“第一个 token 上的汇聚”
# （正文第 3 节）；Pythia-160M 在 Pile 上训练了约 3000 亿个 token，StreamingLLM 的表 2 也用过 Pythia 系列。
# 这里不用 transformers，而是照 GPT-NeoX 的结构自己写前向（约 40 行），这样可以随意改注意力掩码。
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
parser.add_argument("--export", type=Path, default=None, help="把配图用的数据另存为 JSON")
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
REPO = "EleutherAI/pythia-160m"
W = {k: v.float() for k, v in load_file(hf_hub_download(REPO, "model.safetensors")).items()}
tok = Tokenizer.from_file(hf_hub_download(REPO, "tokenizer.json"))
L, H, D = 12, 12, 768
HD, ROT = D // H, int(D // H * 0.25)                                   # 每头 64 维，只有前 16 维做旋转


def layer_norm(x, name):
    return F.layer_norm(x, (D,), W[name + ".weight"], W[name + ".bias"], 1e-5)


def rotary(x, pos):
    inv = 1.0 / 10000 ** (torch.arange(0, ROT, 2).float() / ROT)
    ang = pos.float()[:, None] * inv
    cos, sin = torch.cat([ang.cos()] * 2, -1), torch.cat([ang.sin()] * 2, -1)
    r, rest = x[..., :ROT], x[..., ROT:]
    r1, r2 = r[..., :ROT // 2], r[..., ROT // 2:]
    return torch.cat([r * cos + torch.cat([-r2, r1], -1) * sin, rest], -1)


@torch.no_grad()
def forward(ids, keep=None, hook=None):
    """GPT-NeoX 前向（并行残差：x + attn(ln1 x) + mlp(ln2 x)）。
    keep：(T, T) 布尔掩码，True = 这个 key 可见；默认是因果掩码。hook(层号, 注意力, 残差) 用来记录中间量。"""
    T = ids.shape[1]
    keep = torch.tril(torch.ones(T, T, dtype=torch.bool)) if keep is None else keep
    x = W["gpt_neox.embed_in.weight"][ids]
    pos = torch.arange(T)
    for l in range(L):
        p = f"gpt_neox.layers.{l}."
        h = layer_norm(x, p + "input_layernorm")
        qkv = (h @ W[p + "attention.query_key_value.weight"].T + W[p + "attention.query_key_value.bias"])
        q, k, v = qkv.view(*ids.shape, H, 3 * HD).transpose(1, 2).split(HD, -1)
        q, k = rotary(q, pos), rotary(k, pos)
        s = (q @ k.transpose(-1, -2)) / math.sqrt(HD)
        a = torch.softmax(s.masked_fill(~keep, float("-inf")), -1)
        o = (a @ v).transpose(1, 2).reshape(*ids.shape, D)
        attn = o @ W[p + "attention.dense.weight"].T + W[p + "attention.dense.bias"]
        h2 = layer_norm(x, p + "post_attention_layernorm")
        mlp = F.gelu(h2 @ W[p + "mlp.dense_h_to_4h.weight"].T + W[p + "mlp.dense_h_to_4h.bias"])
        mlp = mlp @ W[p + "mlp.dense_4h_to_h.weight"].T + W[p + "mlp.dense_4h_to_h.bias"]
        x = x + attn + mlp
        if hook:
            hook(l, a, x)
    return layer_norm(x, "gpt_neox.final_layer_norm") @ W["embed_out.weight"].T


def loss_of(ids, keep=None, start=0):
    """一条一条算（一次 8 条的 logits 要占 1.6 GB），返回从第 start 个位置起的平均损失。"""
    total = 0.0
    for row in ids:
        logits = forward(row[None], keep)[0]
        total += F.cross_entropy(logits[start:-1], row[start + 1:], reduction="sum").item()
    return total / (ids.shape[0] * (ids.shape[1] - 1 - start))
# endregion model

# region data
val = "\n".join(p["text"] for p in load_poems(17439) if p["split"] == "val")
stream = torch.tensor(tok.encode(val).ids)
T = 1024
seqs = stream[:8 * T].view(8, T)
print(f"验证集唐诗 {len(val):,} 字 → {len(stream):,} 个 Pythia token；取 8 条 × {T} 个 token")
print(f"整段注意力（每个 token 能看到前面所有 token）的损失：{loss_of(seqs):.3f}")
# endregion data

print()
# region sink-by-layer
# 每层所有头、位置 ≥ 64 的 query 分给第 1 个 token 的注意力平均是多少（均匀分配时约 1/位置 ≈ 0.2%）。
share, mact = [], []
def record(l, a, x):
    share.append(a[:, :, 64:, 0].mean().item())
    v = x.abs()
    flat = v.flatten().argmax().item()
    mact.append((v.max().item(), v.median().item(), flat // D % T, flat % D, flat // D // T))
forward(seqs[:2], hook=record)                                         # 两条序列足够看清楚
for l in range(L):
    m, med, t_, d_, b_ = mact[l]
    print(f"第 {l:>2} 层：分给第 1 个 token 的注意力 {share[l]:5.1%}   残差流最大值 {m:6.1f}"
          f"（中位数 {med:.2f}，在第 {t_:>2} 个 token {tok.decode([int(seqs[b_, t_])])!r} 的第 {d_} 维）")
# endregion sink-by-layer

print()
# region sink-what
# 汇聚到底认的是“内容”还是“位置”？把每条序列的第 1 个 token 换掉，再看第 6 层（中间层）分给它的注意力。
def share_at(ids, layer=6):
    out = {}
    forward(ids[:2], hook=lambda l, a, x: out.setdefault(l, a[:, :, 64:, 0].mean().item()))
    return out[layer]

g = torch.Generator().manual_seed(0)
variants = {
    "原样（一个普通的字）": seqs,
    "第 1 个 token 换成换行符": torch.cat([torch.full((8, 1), tok.encode("\n").ids[0]), seqs[:, 1:]], 1),
    "第 1 个 token 换成随机 token": torch.cat([torch.randint(0, 50000, (8, 1), generator=g), seqs[:, 1:]], 1),
    "去掉前 100 个 token（换一个字当开头）": seqs[:, 100:],
}
for name, ids in variants.items():
    print(f"{name:<26} 第 6 层分给第 1 个 token 的注意力 {share_at(ids):5.1%}")
# endregion sink-what

print()
# region sink-stream
# StreamingLLM 表 1、表 2 的做法：每个 token 只能看见最近 window 个 token（窗口注意力），再加上最开头的 n_sink 个。
# 序列不超过 Pythia 的训练长度 2048，位置编号不用改，用掩码就能精确模拟“踢掉旧 KV”的效果。
def window_keep(T, window, n_sink):
    i, j = torch.arange(T)[:, None], torch.arange(T)[None, :]
    return (j <= i) & ((i - j < window) | (j < n_sink))

window = 128
stream_rows = {"整段注意力": loss_of(seqs, start=window)}
for n_sink in (0, 1, 2, 4, 8):
    stream_rows[f"{n_sink}+{window}"] = loss_of(seqs, window_keep(T, window, n_sink), start=window)
for k_, v_ in stream_rows.items():
    print(f"{k_:<10} 位置 {window} 之后的损失 {v_:.3f}")
# endregion sink-stream

print()
# region sink-ablate
# 换一种“拿掉汇聚”的方式：从头到尾谁都不许看第 1 个 token（其余位置重新归一化）。
keep = torch.tril(torch.ones(T, T, dtype=torch.bool))
keep[:, 0] = False
keep[0, 0] = True                                                      # 第 1 个 token 自己总得看点什么
out = {}
forward(seqs[:2], keep, hook=lambda l, a, x: out.setdefault(l, a[:, :, 64:, 1].mean().item()))
print(f"谁都不许看第 1 个 token：损失 {loss_of(seqs, keep, start=window):.3f}（原来 {stream_rows['整段注意力']:.3f}）；"
      f"第 6 层分给第 2 个 token 的注意力 {out[6]:.1%}")
# endregion sink-ablate

if args.export:
    args.export.write_text(json.dumps({"share": share, "mact": mact, "stream": stream_rows,
                                       "what": {k: share_at(v) for k, v in variants.items()}},
                                      indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", args.export)
