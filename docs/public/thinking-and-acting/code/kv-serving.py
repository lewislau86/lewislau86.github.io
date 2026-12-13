# 第 1.11 章：以 KV 缓存为中心的推理系统——用一个小模拟器算清楚分页、前缀缓存与预填充/解码分离
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/kv-serving
#
# 依赖：只用 Python 标准库。几十秒跑完，随机数固定种子，输出固定。
#   python kv-serving.py                     # 打印正文里的全部结果
#   python kv-serving.py --export out.json   # 另存配图用的数据
#
# 这里没有真正的模型，也没有 GPU：缓存里存的是“哪些 token 的 K、V 已经算过”，
# 时间和字节按公开的硬件参数估算（每个假设都写在用到它的地方）。
# 要说明的是结构性的结论：浪费从哪里来、命中率受什么影响、什么时候值得把 KV 搬来搬去。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import json
import math
import random
from collections import OrderedDict
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--export", type=Path, default=None)
args = parser.parse_args()
OUT = {}

# region kv-bytes
# 每个 token 的 KV 字节数 = 2（K 和 V）× 层数 × KV 头数 × 每头维度 × 2 字节（BF16）；
# MLA 只存一个 512 维的潜在向量和 64 维带位置的 K，不分 K、V，也不分头。
MODELS = {
    "LLaMA-65B（MHA，64 个 KV 头）": 2 * 80 * 64 * 128 * 2,
    "Llama 3 70B（GQA，8 个 KV 头）": 2 * 80 * 8 * 128 * 2,
    "DeepSeek-V3（MLA）": 61 * (512 + 64) * 2,
    "Qwen2.5-0.5B（GQA，2 个 KV 头）": 2 * 24 * 2 * 64 * 2,
}
for name, b in MODELS.items():
    print(f"{name:<24} 每个 token {b / 1024:7.1f} KiB；100 GB 放得下 {100e9 / b / 1e3:6.0f}K 个 token，"
          f"约 {100e9 / b / 32768:5.1f} 个 32K 的会话")
# endregion kv-bytes
print()


# region paged
def lengths(rng, n):
    """聊天请求的输入、输出长度：对数正态分布，均值约 150 和 300 个 token，截断到 2048 以内。"""
    out = []
    while len(out) < n:
        p, o = int(rng.lognormvariate(4.6, 0.9)), int(rng.lognormvariate(5.4, 0.8))
        if 1 <= p and 1 <= o and p + o <= 2048:
            out.append((p, o))
    return out


def utilization(reqs, block=16):
    """逐个解码步累计：实际存着的 token 数 ÷ 为它占用的槽位数。三种分配方式：
      按最大长度预留：每个请求一来就占 2048 个槽位（Orca 论文实现里的 Max）；
      按真实长度预留：事先知道输出多长，一来就占 输入+输出 个槽位（Orca 的 Oracle，现实中做不到）；
      分页：每次只多占一个块，块里没填满的部分才是浪费（vLLM）。"""
    used = res_max = res_oracle = res_paged = 0
    for p, o in reqs:
        for s in range(1, o + 1):
            cur = p + s
            used += cur
            res_max += 2048
            res_oracle += p + o
            res_paged += math.ceil(cur / block) * block
    return {"按最大长度预留": used / res_max, "按真实长度预留": used / res_oracle, "分页（每块 16 个 token）": used / res_paged}


reqs = lengths(random.Random(0), 2000)
print(f"2000 个聊天请求，平均输入 {sum(p for p, _ in reqs) / 2000:.0f}、输出 {sum(o for _, o in reqs) / 2000:.0f} 个 token")
util = utilization(reqs)
for name, u in util.items():
    print(f"{name:<14} 槽位里真正存着 KV 的比例 {u:6.1%}   同样的显存能同时服务的请求数 ×{u / util['按最大长度预留']:.1f}")
OUT["paged"] = util
# endregion paged
print()

# region workload
# 一个 Agent 的会话：所有会话共用同一段系统提示和工具说明；每一轮，模型输出一次工具调用，
# 工具返回一段结果，追加到历史里，下一轮把整个历史再发一次。
SYS = 5000                                         # 系统提示 + 工具说明的 token 数
DECODE_S = 0.02                                    # 解码每个 token 约 20 ms


def make_sessions(seed, n=200, tool_mean=3.0, arrival=0.25):
    """返回 [(到达时间, 会话号, 第几轮, 段列表, 输出长度)]。段 = (内容编号, 长度)：内容编号相同，token 就相同。
    会话按泊松过程到达，平均每秒 arrival 个；工具调用平均 3 秒时，同时在跑的会话约 23 个。"""
    rng = random.Random(seed)
    events, t = [], 0.0
    for sid in range(n):
        turns = rng.randint(5, 30)
        steps = [(rng.randint(50, 400), min(4000, int(rng.lognormvariate(6.4, 0.8)))) for _ in range(turns)]
        t += rng.expovariate(arrival)
        clock = t
        hist = [("sys", SYS), (f"task{sid}", rng.randint(100, 400))]
        for k, (out_len, obs_len) in enumerate(steps):
            events.append((clock, sid, k, list(hist), out_len))
            hist += [(f"out{sid}.{k}", out_len), (f"obs{sid}.{k}", obs_len)]
            clock += out_len * DECODE_S + rng.expovariate(1 / tool_mean)
    events.sort(key=lambda e: e[0])
    return events


EVENTS = make_sessions(0)
prompt_tok = sum(sum(n for _, n in segs) for _, _, _, segs, _ in EVENTS)
out_tok = sum(o for *_, o in EVENTS)
span = {}
for clock, sid, *_ in EVENTS:
    span[sid] = (min(span.get(sid, (clock, clock))[0], clock), clock)
busy = sum(b - a for a, b in span.values()) / (EVENTS[-1][0] - EVENTS[0][0])
print(f"{len(EVENTS)} 次请求（200 个会话，每个 5–30 轮，平均约 {busy:.0f} 个会话同时在跑），平均每次输入 "
      f"{prompt_tok / len(EVENTS):,.0f} 个 token、输出 {out_tok / len(EVENTS):.0f} 个，输入:输出 ≈ {prompt_tok / out_tok:.0f}:1")
# endregion workload


# region radix
class PrefixCache:
    """按块组织的前缀树（vLLM 的哈希块、SGLang 的基数树在这里等价）：每个节点是一块 64 个 token，
    只有整块相同、而且前面的所有块也都相同，才算命中。容量满了就淘汰“最久没用过的叶子”。
    访问一条路径时从叶子往根依次刷新时间，于是最旧的节点一定是叶子，淘汰是 O(1)。"""

    def __init__(self, capacity_tokens, block=64):
        self.block, self.cap = block, capacity_tokens // block
        self.root, self.lru = {}, OrderedDict()            # 节点 = 子节点字典；lru: id(节点) → (父节点, 键)

    def blocks(self, segs):
        """把段列表切成整块；每块的“内容”是它覆盖的 (内容编号, 起点, 终点) 片段，不满一块的尾巴不缓存。"""
        out, cur, fill = [], [], 0
        for seg, n in segs:
            pos = 0
            while pos < n:
                take = min(n - pos, self.block - fill)
                cur.append((seg, pos, pos + take))
                pos, fill = pos + take, fill + take
                if fill == self.block:
                    out.append(tuple(cur))
                    cur, fill = [], 0
        return out

    def serve(self, prompt, output):
        """返回命中的 token 数；然后把 输入 + 输出 写进缓存（下一轮的输入会包含这次的输出）。"""
        node, hit = self.root, 0
        for key in self.blocks(prompt):
            if key not in node:
                break
            node, hit = node[key], hit + self.block
        path, node = [], self.root
        for key in self.blocks(prompt + output):
            if key not in node:
                node[key] = {}
            path.append((node, key))
            node = node[key]
        for parent, key in reversed(path):                 # 叶子先刷新，祖先后刷新
            nid = id(parent[key])
            self.lru.pop(nid, None)
            self.lru[nid] = (parent, key)
        while len(self.lru) > self.cap:
            _, (parent, key) = self.lru.popitem(last=False)
            del parent[key]
        return hit


def run(events, capacity, variant="共享"):
    """variant：
      共享          —— 所有会话共用一份系统提示的缓存；
      按会话隔离    —— 每个会话的缓存互不共享（多租户时用 cache_salt 隔离就是这样）；
      时间戳        —— 系统提示开头放了一个每次请求都不同的东西（精确到秒的时间戳、请求编号）；
      JSON 重排     —— 工具结果是 JSON，每次重新序列化时键的顺序不固定。"""
    cache = PrefixCache(capacity)
    hits = total = 0
    per_req = []
    for clock, sid, k, segs, out_len in events:
        segs = list(segs)
        if variant == "按会话隔离":
            segs[0] = (f"sys@{sid}", SYS)
        elif variant == "时间戳":
            segs = [(f"time@{sid}.{k}", 20)] + segs
        elif variant == "JSON 重排":
            segs = [(f"{s}@{k}", n) if s.startswith("obs") else (s, n) for s, n in segs]
        h = cache.serve(segs, [(f"out{sid}.{k}", out_len)])
        n = sum(x for _, x in segs)
        hits, total = hits + h, total + n
        per_req.append((n, h, out_len))
    return hits / total, per_req
# endregion radix

# region sweep
INF = 10 ** 12
CAPS = [INF, 2_000_000, 1_000_000, 500_000, 250_000, 125_000]
hit, per_req_shared = {}, {}
print()
for variant in ("共享", "按会话隔离", "JSON 重排", "时间戳"):
    caps = CAPS if variant != "时间戳" else [INF]
    hit[variant] = {}
    for cap in caps:
        r, per_req = run(EVENTS, cap, variant)
        hit[variant][cap] = r
        if cap == INF:
            per_req_shared[variant] = per_req
    row = "  ".join(f"{'不限' if c == INF else f'{c // 1000}K'}:{r:6.1%}" for c, r in hit[variant].items())
    print(f"{variant:<6} 命中率（按缓存容量，单位 token） {row}")
OUT["hit"] = {v: {str(c): r for c, r in d.items()} for v, d in hit.items()}
# endregion sweep

# region gaps
# 工具调用变慢：会话在等工具时，它的 KV 仍占着缓存，同时在跑的会话变多。
slow = make_sessions(0, tool_mean=30.0)
for cap in (INF, 1_000_000):
    r, _ = run(slow, cap)
    print(f"工具调用平均 30 秒  容量 {'不限' if cap == INF else f'{cap // 1000}K'} 命中率 {r:.1%}"
          f"（平均 3 秒时 {hit['共享'][cap]:.1%}）")
    OUT.setdefault("slow", {})[str(cap)] = r
# endregion gaps
print()

# region tiers
# 命中之后，要把 KV 从它所在的地方搬进显存；不命中就得重算。按 8 张 H100 的一台机器估算：
#   重算（预填充）每个 token 约 2 × 参数量 次运算，按 BF16 峰值 989 TFLOPS 的 50% 算，8 张卡一起；
#   从 CPU 内存搬：PCIe 每卡约 50 GB/s；从本机 SSD 搬：全机合计约 25 GB/s；从别的机器搬：RDMA 每卡 400 Gb/s。
COMPUTE = 8 * 989e12 * 0.5
TIERS = {"CPU 内存": 8 * 50e9, "别的机器（RDMA）": 8 * 50e9, "本机 SSD": 25e9}
for name, params, b in (("LLaMA-65B（MHA）", 65e9, MODELS["LLaMA-65B（MHA，64 个 KV 头）"]),
                        ("Llama 3 70B（GQA）", 70.6e9, MODELS["Llama 3 70B（GQA，8 个 KV 头）"]),
                        ("DeepSeek-V3（MLA）", 37e9, MODELS["DeepSeek-V3（MLA）"])):
    redo = 2 * params / COMPUTE
    load = "  ".join(f"{t} {b / bw * 1e6:5.2f} µs" for t, bw in TIERS.items())
    print(f"{name:<16} 每个 token：重算 {redo * 1e6:5.1f} µs   搬回来 {load}")
print("（DeepSeek-V3 按每个 token 激活的 370 亿参数算；注意力本身的运算随上下文增长，没有计入，所以重算只会更贵）")
# endregion tiers
print()

# region pricing
# 同一批 Agent 请求（缓存不限、共享系统提示）按 token 计费。价格都写成“不缓存的输入价 = 1”的倍数：
PRICES = {
    "读 0.1×，写 1.25×（Anthropic，5 分钟）": (0.1, 1.25),
    "读 0.1×，写不加价（OpenAI GPT-5.1）": (0.1, 1.0),
    "读约 0.033×，写不加价（DeepSeek V4 Pro）": (0.044 / 1.32, 1.0),
}


def input_cost(per_req, read, write):
    """命中的部分按“读”收费，没命中的部分算一次、按“写”收费（写进缓存给下一轮用）。"""
    return sum(h * read + (n - h) * write for n, h, _ in per_req) / sum(n for n, _, _ in per_req)


price = {}
for name, (rd, wr) in PRICES.items():
    a = input_cost(per_req_shared["共享"], rd, wr)
    b = input_cost(per_req_shared["时间戳"], rd, wr)
    price[name] = (a, b)
    print(f"{name:<28} 输入费用是不缓存的 {a:6.1%}；系统提示开头加了时间戳：{b:6.1%}")
OUT["price"] = price
# endregion pricing
print()

# region pd
# 预填充和解码放在一起还是分开：Llama 3 70B，8 张 H100 做张量并行，BF16。
PARAMS, LAYERS, DMODEL = 70.6e9, 80, 8192
HBM = 8 * 3.35e12                                   # 8 张卡的显存带宽合计
KV_TOK = MODELS["Llama 3 70B（GQA，8 个 KV 头）"]


def prefill_s(n):
    """预填充 n 个 token：线性部分 2 × 参数量 × n，加上因果注意力约 2 × 层数 × 宽度 × n²。"""
    return (2 * PARAMS * n + 2 * LAYERS * DMODEL * n * n) / COMPUTE


def decode_step_s(batch, ctx, extra_prefill=0):
    """解码一步：读一遍权重 + 读这一批请求的全部 KV（受带宽限制），和运算（受算力限制）取较大的那个。
    extra_prefill：同一步里顺带做的预填充 token 数（混合批处理 / 分块预填充）。"""
    mem = (PARAMS * 2 + batch * ctx * KV_TOK) / HBM
    flops = 2 * PARAMS * batch / COMPUTE + (prefill_s(extra_prefill) if extra_prefill else 0)
    return max(mem, flops)


base = decode_step_s(32, 8192)
print(f"32 个请求、各 8K 上下文，纯解码一步 {base * 1e3:.1f} ms")
pd_rows = {}
for name, extra in (("同一步里塞进一个 8K 的完整预填充", 8192), ("分块预填充，每步 2048 个 token", 2048),
                    ("分块预填充，每步 512 个 token", 512)):
    s = decode_step_s(32, 8192, extra)
    steps = math.ceil(8192 / extra)
    pd_rows[name] = s * 1e3
    print(f"{name:<22} 这一步 {s * 1e3:6.1f} ms（×{s / base:4.1f}），持续 {steps:>2} 步")
OUT["pd_steps"] = {"纯解码": base * 1e3, **pd_rows}
print()
print("分开部署时，预填充完要把 KV 传给解码机器：")
transfer = {}
for n in (1024, 8192, 32768, 131072):
    kv = n * KV_TOK
    row = [f"{n // 1024:>3}K 上下文：KV {kv / 2 ** 30:5.2f} GiB，预填充 {prefill_s(n):6.2f} s"]
    for net, bw in (("8×400 Gb/s RDMA", 8 * 50e9), ("25 Gb/s 以太网", 25e9 / 8)):
        row.append(f"{net} 传 {kv / bw:7.3f} s（{kv / bw / prefill_s(n):6.1%}）")
        transfer.setdefault(net, []).append(kv / bw / prefill_s(n))
    print("  ".join(row))
OUT["transfer"] = transfer
# endregion pd

if args.export:
    args.export.write_text(json.dumps(OUT, indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", args.export)
