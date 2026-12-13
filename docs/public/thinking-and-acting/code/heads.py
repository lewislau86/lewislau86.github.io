# 第 1.12 章：注意力在学什么——归纳头、检索头与有效上下文
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/induction-retrieval-heads
#
# 依赖：torch、safetensors、tokenizers、huggingface_hub（与第 1.6 章的 attention-sink.py 相同）。
# 在 Pythia-160M 上找前一个 token 头、归纳头、检索头，做消融和“大海捞针”。
# 第一次运行会下载 EleutherAI/pythia-160m（约 330 MB；国内可设 HF_ENDPOINT=https://hf-mirror.com），4 核 CPU 约 8 分钟。
# 结果缓存在 .cache/heads.json，可以用 --max-seconds 分几次跑。语料是 TinyLLM 的统一唐诗语料。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import json
import math
import random
import time
from pathlib import Path

import torch
from torch.nn import functional as F

parser = argparse.ArgumentParser()
parser.add_argument("--cache", type=Path, default=Path(".cache/heads.json"))
parser.add_argument("--max-seconds", type=float, default=None, help="本次最多算这么多秒，没算完的下次接着算")
parser.add_argument("--export", type=Path, default=None)
args = parser.parse_args()
torch.set_num_threads(4)
CACHE = json.loads(args.cache.read_text()) if args.cache.exists() else {}
T0 = time.time()


def cached(name, fn):
    """每项结果算一次，存进缓存文件；超过 --max-seconds 就退出，下次接着算。"""
    if name not in CACHE:
        if args.max_seconds and time.time() - T0 > args.max_seconds:
            raise SystemExit("已用完 --max-seconds；再运行一次接着算")
        CACHE[name] = fn()
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        args.cache.write_text(json.dumps(CACHE, ensure_ascii=False))
    return CACHE[name]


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

POEMS = load_poems(17439)
OUT = {}


# region pythia
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from tokenizers import Tokenizer

REPO = "EleutherAI/pythia-160m"
W = {k: v.float() for k, v in load_file(hf_hub_download(REPO, "model.safetensors")).items()}
tok = Tokenizer.from_file(hf_hub_download(REPO, "tokenizer.json"))
L, H, D = 12, 12, 768
HD, ROT = D // H, int(D // H * 0.25)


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
def forward(ids, ablate=(), hook=None):
    """GPT-NeoX 前向（同第 1.6 章）。ablate：要关掉的头 [(层, 头), ...]，把它们的输出置零；
    hook(层号, 注意力) 用来记录注意力。ids 形状 (B, T)。"""
    B, T = ids.shape
    causal = torch.tril(torch.ones(T, T, dtype=torch.bool))
    x = W["gpt_neox.embed_in.weight"][ids]
    pos = torch.arange(T)
    off = torch.ones(L, H)
    for l, h in ablate:
        off[l, h] = 0.0
    for l in range(L):
        p = f"gpt_neox.layers.{l}."
        hdn = layer_norm(x, p + "input_layernorm")
        qkv = hdn @ W[p + "attention.query_key_value.weight"].T + W[p + "attention.query_key_value.bias"]
        q, k, v = qkv.view(B, T, H, 3 * HD).transpose(1, 2).split(HD, -1)
        q, k = rotary(q, pos), rotary(k, pos)
        a = torch.softmax(((q @ k.transpose(-1, -2)) / math.sqrt(HD)).masked_fill(~causal, float("-inf")), -1)
        if hook:
            hook(l, a)
        o = ((a @ v) * off[l][None, :, None, None]).transpose(1, 2).reshape(B, T, D)
        attn = o @ W[p + "attention.dense.weight"].T + W[p + "attention.dense.bias"]
        h2 = layer_norm(x, p + "post_attention_layernorm")
        mlp = F.gelu(h2 @ W[p + "mlp.dense_h_to_4h.weight"].T + W[p + "mlp.dense_h_to_4h.bias"])
        x = x + attn + mlp @ W[p + "mlp.dense_4h_to_h.weight"].T + W[p + "mlp.dense_4h_to_h.bias"]
    return layer_norm(x, "gpt_neox.final_layer_norm")


def logits(hidden):
    return hidden @ W["embed_out.weight"].T
# endregion pythia


# region scores
# Olsson 等的行为定义：在“随机 token 重复两遍”上，
#   前一个 token 分数 = 位置 i 分给 i−1 的注意力；
#   归纳分数（前缀匹配）= 第二遍位置 i 分给“上一遍里同一个 token 的下一个位置”的注意力。
N_REP = 100
gr = torch.Generator().manual_seed(0)
rand = torch.randint(1000, 20000, (8, N_REP), generator=gr)
REP_P = torch.cat([rand, rand], 1)                                    # (8, 200)


def head_scores():
    prev, ind = torch.zeros(L, H), torch.zeros(L, H)
    i = torch.arange(N_REP, 2 * N_REP)

    def hook(l, a):
        prev[l] = a[:, :, torch.arange(1, 2 * N_REP), torch.arange(0, 2 * N_REP - 1)].mean((0, 2))
        ind[l] = a[:, :, i, i - N_REP + 1].mean((0, 2))
    forward(REP_P, hook=hook)
    return prev.tolist(), ind.tolist()


def copy_acc(hidden):
    """第二遍里，下一个 token 预测对的比例（Pythia-160M 的 logits 动辄几百，随机 token 上的损失没有可读性，所以看准确率）。"""
    return (logits(hidden[:, N_REP:-1]).argmax(-1) == REP_P[:, N_REP + 1:]).float().mean().item()


prev_s, ind_s = (torch.tensor(t) for t in cached("pythia-scores", head_scores))
rank = lambda s: [(int(j) // H, int(j) % H) for j in s.flatten().argsort(descending=True)]
TOP_IND, TOP_PREV = rank(ind_s), rank(prev_s)
print("前一个 token 分数最高的头：" + "  ".join(f"{l}.{h} {prev_s[l, h]:.2f}" for l, h in TOP_PREV[:4]))
print("归纳分数最高的头：        " + "  ".join(f"{l}.{h} {ind_s[l, h]:.2f}" for l, h in TOP_IND[:6]))
print(f"归纳分数 > 0.3 的头：{int((ind_s > 0.3).sum())} 个（共 {L * H} 个），分布在第 "
      f"{sorted({l for l, h in TOP_IND if ind_s[l, h] > 0.3})} 层")
OUT["prev"], OUT["ind"] = prev_s.tolist(), ind_s.tolist()
# endregion scores

print()
# region compose
# 归纳头靠“前一个 token 头”先把上一个 token 的信息写进当前位置（K 组合）。关掉前一个 token 分数最高的几个头，
# 看归纳头还认不认得出“上一遍里同一个 token 的下一个位置”。
def induction_after(ablate):
    ind = torch.zeros(L, H)
    i = torch.arange(N_REP, 2 * N_REP)

    def hook(l, a):
        ind[l] = a[:, :, i, i - N_REP + 1].mean((0, 2))
    acc = copy_acc(forward(REP_P, ablate, hook=hook))
    return [ind[l, h].item() for l, h in TOP_IND[:6]], acc


PREV_EARLY = [(l, h) for l, h in TOP_PREV if l < min(l2 for l2, _ in TOP_IND[:6])][:3]
for name, abl in (("不关", ()), (f"关掉前一个 token 头 {' '.join(f'{l}.{h}' for l, h in PREV_EARLY)}", PREV_EARLY),
                  ("关掉同样几层里另外 3 个头", [(l, (h + 5) % H) for l, h in PREV_EARLY])):
    ind_after, rep = cached(f"compose-{name}", lambda abl=abl: induction_after(abl))
    print(f"{name:<26} 前 6 个归纳头的归纳分数 " + " ".join(f"{x:.2f}" for x in ind_after) + f"   第二遍复制的准确率 {rep:.0%}")
    OUT.setdefault("compose", {})[name] = [ind_after, rep]
# endregion compose

print()
# region ablate
# 关掉归纳分数最高的 k 个头，和随机关掉 k 个头（3 次取平均）比较：
#   第二遍随机 token 的复制准确率、唐诗上的上下文学习分数（第 40–60 个 token 的损失 − 第 480–520 个的）、唐诗上的整体损失。
val = "\n".join(p["text"] for p in POEMS if p["split"] == "val")
stream = torch.tensor(tok.encode(val).ids)
TEXT = stream[:8 * 1024].view(8, 1024)


def measure(ablate):
    rep = copy_acc(forward(REP_P, ablate))
    ce = torch.cat([F.cross_entropy(logits(forward(row[None], ablate)[0, :-1]), row[1:], reduction="none")[None]
                    for row in TEXT])
    return rep, (ce[:, 40:60].mean() - ce[:, 480:520].mean()).item(), ce.mean().item()


def random_heads(k, seed):
    rng = random.Random(seed)
    pool = [(l, h) for l in range(L) for h in range(H) if (l, h) not in TOP_IND[:12]]
    return rng.sample(pool, k)


abl = {"不关": cached("abl-none", lambda: measure(()))}
for k in (3, 6, 12):
    abl[f"关掉归纳分数最高的 {k} 个"] = cached(f"abl-ind-{k}", lambda k=k: measure(TOP_IND[:k]))
    rs = [cached(f"abl-rand-{k}-{s}", lambda k=k, s=s: measure(random_heads(k, s))) for s in range(3)]
    abl[f"随机关掉 {k} 个（3 次平均）"] = [sum(r[j] for r in rs) / 3 for j in range(3)]
for name, (rep, icl, ce) in abl.items():
    print(f"{name:<18} 第二遍复制的准确率 {rep:4.0%}   唐诗上：上下文学习分数 {icl:+.3f}  整体损失 {ce:.3f}")
OUT["ablate"] = abl
# endregion ablate

print()
# region needle
# 大海捞针：唐诗当“草堆”，中间插一句英文“针”：The secret words are: w1 w2 w3 w4.
# 末尾再问一次 “The secret words are:”，看模型能不能把 4 个词接出来（逐词看贪心预测是否正确）。
WORDS = ("apple river stone cloud tiger garden window silver forest candle mirror rocket violin pepper castle dragon "
         "orange anchor basket bottle button camera carpet circle copper desert doctor engine finger flower glass "
         "hammer island jacket ladder lemon magnet marble needle ocean palace pencil pillow planet pocket rabbit "
         "ribbon saddle shadow spider summer ticket tunnel turtle wallet winter wizard yellow").split()
CUE = tok.encode("\nThe secret words are:").ids


def needle_case(length, depth, seed, with_needle=True):
    rng = random.Random(seed)
    key = [tok.encode(" " + w).ids[0] for w in rng.sample(WORDS, 4)]
    needle = CUE + key + tok.encode(".\n").ids
    hay_len = length - len(needle) - len(CUE) - len(key)
    start = rng.randrange(0, len(stream) - hay_len)
    hay = stream[start:start + hay_len].tolist()
    at = int(round(depth * hay_len))
    body = hay[:at] + (needle if with_needle else []) + hay[at:]
    ids = body + CUE + key
    return torch.tensor(ids)[None], len(ids) - len(key), (len(hay[:at]) + len(CUE), len(hay[:at]) + len(CUE) + 4)


def needle_acc(length, depth, ablate=(), n=6, with_needle=True):
    hit = 0
    for s in range(n):
        ids, q, _ = needle_case(length, depth, 1000 * length + s, with_needle)
        pred = logits(forward(ids, ablate)[0, q - 1:-1]).argmax(-1)
        hit += (pred == ids[0, q:]).float().mean().item()
    return hit / n


DEPTHS = (0.0, 0.25, 0.5, 0.75, 1.0)
needle = {}
for length in (256, 1024, 2000):
    needle[length] = [cached(f"needle-{length}-{d}", lambda length=length, d=d: needle_acc(length, d)) for d in DEPTHS]
    print(f"总长 {length:>4} 个 token，针的深度 " + "  ".join(f"{d:.0%}:{a:5.0%}" for d, a in zip(DEPTHS, needle[length])))
blind = cached("needle-blind", lambda: needle_acc(1024, 0.5, with_needle=False))
print(f"对照：草堆里没有针  {blind:.0%}")
OUT["needle"], OUT["needle_blind"] = needle, blind
# endregion needle

print()
# region retrieval
# 检索头（Wu 等的定义）：生成针里的第 j 个词时，如果某个头注意力最大的位置正好是针里的这个词，就记一次“复制粘贴”；
# 检索分数 = 这样的次数 ÷ 针的长度。在 1024 个 token、各种深度上平均。
def retrieval_scores():
    score, n = torch.zeros(L, H), 0
    for d in DEPTHS:
        for s in range(6):
            ids, q, (n0, n1) = needle_case(1024, d, 1000 * 1024 + s)
            rec = {}
            forward(ids, hook=lambda l, a: rec.__setitem__(l, a[0, :, q - 1:-1].argmax(-1)))   # (H, 4)
            target = torch.arange(n0, n1)
            for l in range(L):
                score[l] += (rec[l] == target[None, :]).float().mean(-1)
            n += 1
    return (score / n).tolist()


ret_s = torch.tensor(cached("retrieval-scores", retrieval_scores))
TOP_RET = rank(ret_s)
print("检索分数最高的头：" + "  ".join(f"{l}.{h} {ret_s[l, h]:.2f}（归纳 {ind_s[l, h]:.2f}）" for l, h in TOP_RET[:6]))
print(f"检索分数 > 0.1 的头：{int((ret_s > 0.1).sum())} 个；其中归纳分数也 > 0.3 的 "
      f"{int(((ret_s > 0.1) & (ind_s > 0.3)).sum())} 个")
for k in (3, 6):
    a = cached(f"needle-abl-ret-{k}", lambda k=k: needle_acc(1024, 0.5, TOP_RET[:k]))
    r = sum(cached(f"needle-abl-rand-{k}-{s}", lambda k=k, s=s: needle_acc(1024, 0.5, random_heads(k, s + 10)))
            for s in range(3)) / 3
    print(f"总长 1024、深度 50%：关掉检索分数最高的 {k} 个头 → {a:.0%}；随机关掉 {k} 个 → {r:.0%}"
          f"（不关 {needle[1024][2]:.0%}）")
    OUT.setdefault("needle_ablate", {})[k] = [a, r]
OUT["ret"] = ret_s.tolist()
# endregion retrieval

if args.export:
    args.export.write_text(json.dumps(OUT, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", args.export)
