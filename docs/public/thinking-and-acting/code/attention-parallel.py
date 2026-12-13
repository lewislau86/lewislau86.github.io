# 第 1.0 章：先导——注意力在算什么，以及怎样把它分给多张卡
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/attention-math
#
# 依赖：torch（pip install torch）。CPU 上几秒钟跑完，输出固定。
#   python attention-parallel.py                     # 打印正文里的全部结果
#   python attention-parallel.py --export out.json   # 另存配图用的数据
#
# 第二部分用 torch.distributed 的 gloo 后端在本机起 4 个进程，每个进程扮演一张卡，
# 卡之间真的用 all_reduce、all_to_all、点对点收发交换数据（只是走本机的回环网络，不是 NVLink）。
# 所有计算用 float64，所以“分开算”和“一张卡算”的差别只剩浮点舍入。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import json
import math
import os
from pathlib import Path

import torch
import torch.distributed as dist
import torch.multiprocessing as mp
from torch.nn import functional as F

DT = torch.float64


# region tiny
def tiny_example():
    """1 条文本、2 个 token、2 个头、每头 1 维：先手算得出的分数，再补完缩放、掩码、softmax、乘 V、合并头。"""
    B, T, H, D = 1, 2, 2, 1
    Q = torch.tensor([[[1.0, 2.0], [3.0, 4.0]]], dtype=DT)     # [batch, token, H·D]，token 0 = [头0, 头1]
    K = torch.tensor([[[1.0, 3.0], [2.0, 4.0]]], dtype=DT)
    V = torch.tensor([[[5.0, 7.0], [6.0, 8.0]]], dtype=DT)
    q = Q.view(B, T, H, D).transpose(1, 2)                      # [batch, head, token, D]
    k = K.view(B, T, H, D).transpose(1, 2)
    v = V.view(B, T, H, D).transpose(1, 2)
    scores = q @ k.transpose(-2, -1)                            # 一次 @，两个头各自的 Q_h K_hᵀ
    print("原始分数（头 0、头 1）：", scores[0, 0].tolist(), scores[0, 1].tolist())
    for h in range(H):                                          # 与逐头单独计算完全相同
        assert torch.equal(scores[0, h], q[0, h] @ k[0, h].T)
    mask = torch.tril(torch.ones(T, T, dtype=torch.bool))       # token 0 不许看 token 1
    weights = torch.softmax((scores / math.sqrt(D)).masked_fill(~mask, float("-inf")), dim=-1)
    print("softmax 之后（头 0、头 1）：", [[round(x, 4) for x in row] for row in weights[0, 0].tolist()],
          [[round(x, 4) for x in row] for row in weights[0, 1].tolist()])
    out = weights @ v                                           # [batch, head, token, D]
    merged = out.transpose(1, 2).reshape(B, T, H * D)           # 合并头：转回来，再把 head、D 拼成一维
    print("每个 token 的输出（拼好两个头）：", [[round(x, 4) for x in row] for row in merged[0].tolist()])
    ref = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    print(f"和 PyTorch 的 scaled_dot_product_attention 最大差 {(out - ref).abs().max():.1e}")
# endregion tiny


# region matrix-view
def matrix_view():
    """3 个 token、1 个头、每头 2 维：注意力的两次矩阵乘法里，各有多少个互不依赖的小计算。"""
    Q = torch.tensor([[1, 0], [0, 1], [1, 1]], dtype=DT)       # 每行是一个 token 的 q
    K = torch.tensor([[1, 0], [1, 1], [0, 2]], dtype=DT)
    V = torch.tensor([[1, 0], [0, 1], [2, 2]], dtype=DT)
    T, D = Q.shape
    # 第一次矩阵乘法 S = Q Kᵀ：T × T 个格子，每格是 Q 的一行点乘 K 的一行，彼此不依赖
    S_loop = torch.tensor([[sum(Q[i, c] * K[j, c] for c in range(D)) for j in range(T)] for i in range(T)])
    S = Q @ K.T
    assert torch.equal(S, S_loop)
    print("S = Q Kᵀ：", S.tolist(), " 例如 S[2][1] = q2·k1 = 1×1 + 1×1 =", S[2, 1].item())
    # 因果掩码 + 按行 softmax：每一行要先对自己这一行求和（分母），行与行之间不依赖
    mask = torch.tril(torch.ones(T, T, dtype=torch.bool))
    P = torch.softmax((S / math.sqrt(D)).masked_fill(~mask, float("-inf")), dim=-1)
    print("P（按行 softmax）：", [[round(x, 3) for x in row] for row in P.tolist()])
    # 第二次矩阵乘法 O = P V：每一行 o_i 只用 P 的第 i 行和整个 V
    O = P @ V
    O_rows = torch.stack([sum(P[i, j] * V[j] for j in range(T)) for i in range(T)])
    print("O = P V：", [[round(x, 3) for x in row] for row in O.tolist()],
          f" 逐行算与一次算最大差 {(O - O_rows).abs().max():.1e}")
    # 多个头：把头放到批次维上，一次 @ 就是 H 个独立的矩阵乘法
    H = 4
    Qh, Kh = torch.stack([Q * (h + 1) for h in range(H)]), torch.stack([K for _ in range(H)])
    batched = Qh @ Kh.transpose(-2, -1)
    assert all(torch.equal(batched[h], Qh[h] @ Kh[h].T) for h in range(H))
    print(f"{H} 个头叠成 [{H}, {T}, {D}]，一次 @ 得到 [{H}, {T}, {T}]，与逐头计算逐位相同")
    # 换到真实规模：一层注意力里有多少个互不依赖的点积
    B_, H_, L_ = 1, 64, 8192
    print(f"Llama 3 70B 一层、batch {B_}、{L_} 个 token：S 有 {B_}×{H_}×{L_}×{L_} = {B_ * H_ * L_ * L_:.2e} 个格子，"
          f"因果掩码下要算约一半 {B_ * H_ * L_ * (L_ + 1) // 2:.2e} 个")
    return {"Q": Q.tolist(), "K": K.tolist(), "V": V.tolist(), "S": S.tolist(), "P": P.tolist(), "O": O.tolist()}
# endregion matrix-view


# region axes
def axes_check(gen):
    """S[b,h,i,j]：b、h、i 三个下标互不牵连；只有 j（key）被 softmax 绑在一起。"""
    B, H, T, D = 2, 4, 16, 8
    q, k, v = (torch.randn(B, H, T, D, generator=gen, dtype=DT) for _ in range(3))
    full = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    per_bh = torch.stack([torch.stack([F.scaled_dot_product_attention(q[b, h], k[b, h], v[b, h], is_causal=True)
                                       for h in range(H)]) for b in range(B)])
    mask = torch.tril(torch.ones(T, T, dtype=torch.bool))
    per_row = torch.cat([F.scaled_dot_product_attention(q[:, :, i:i + 1], k, v, attn_mask=mask[i:i + 1])
                         for i in range(T)], dim=2)            # 每个 query 位置单独算
    print(f"按 (batch, 头) 分开算 vs 一起算：最大差 {(per_bh - full).abs().max():.1e}")
    print(f"按 query 位置一行一行算 vs 一起算：最大差 {(per_row - full).abs().max():.1e}")
    # 沿 key 切成两半、各自 softmax 再取平均：错，因为两半的分母不同
    half = T // 2
    qi, ki, vi = q[..., -1:, :], k, v                           # 最后一个 query 能看见全部 key
    a = F.scaled_dot_product_attention(qi, ki[..., :half, :], vi[..., :half, :])
    b = F.scaled_dot_product_attention(qi, ki[..., half:, :], vi[..., half:, :])
    print(f"沿 key 切两半、各自 softmax 后取平均：最大差 {((a + b) / 2 - full[..., -1:, :]).abs().max():.1e}（错）")
# endregion axes


# region merge
def partial(q, k, v, mask=None):
    """一块 key 上的“半成品”：本块的行最大值 m、指数和 l、已经归一化的输出 o。"""
    s = q @ k.transpose(-2, -1) / math.sqrt(q.shape[-1])
    if mask is not None:
        s = s.masked_fill(~mask, float("-inf"))
    m = s.amax(-1, keepdim=True)
    m_safe = torch.where(torch.isinf(m), torch.zeros_like(m), m)   # 整行都被遮住时 m = -inf
    p = torch.exp(s - m_safe)
    l = p.sum(-1, keepdim=True)
    o = (p @ v) / l.clamp_min(1e-300)
    return m, l, o


def merge(a, b):
    """⊕：把两块 key 上的结果合成一块。满足结合律、交换律，所以块可以按任意顺序、在任意卡上算完再合。"""
    (m1, l1, o1), (m2, l2, o2) = a, b
    m = torch.maximum(m1, m2)
    m_safe = torch.where(torch.isinf(m), torch.zeros_like(m), m)
    w1, w2 = l1 * torch.exp(m1 - m_safe), l2 * torch.exp(m2 - m_safe)
    l = w1 + w2
    return m, l, (w1 * o1 + w2 * o2) / l.clamp_min(1e-300)


def merge_check(gen):
    q, k, v = (torch.randn(1, 2, 64, 8, generator=gen, dtype=DT) for _ in range(3))
    full = F.scaled_dot_product_attention(q, k, v)
    blocks = [partial(q, k[..., i:i + 16, :], v[..., i:i + 16, :]) for i in range(0, 64, 16)]
    left = merge(merge(merge(blocks[0], blocks[1]), blocks[2]), blocks[3])     # ((a⊕b)⊕c)⊕d
    tree = merge(merge(blocks[0], blocks[1]), merge(blocks[2], blocks[3]))     # (a⊕b)⊕(c⊕d)
    shuffled = merge(merge(blocks[3], blocks[0]), merge(blocks[2], blocks[1]))  # 打乱顺序
    for name, r in (("从左到右逐块合并", left), ("两两配对、树状合并", tree), ("打乱顺序合并", shuffled)):
        print(f"{name:<12} 与一次算完最大差 {(r[2] - full).abs().max():.1e}")
# endregion merge


# region kv-why
def rope(x, pos):
    """标准 RoPE（第 1.5 章）：位置信息在写进缓存之前就转进了 K 里。"""
    d = x.shape[-1]
    ang = pos.to(DT)[:, None] * (10000.0 ** (-torch.arange(0, d, 2, dtype=DT) / d))
    x1, x2 = x[..., 0::2], x[..., 1::2]
    return torch.stack([x1 * ang.cos() - x2 * ang.sin(), x1 * ang.sin() + x2 * ang.cos()], -1).flatten(-2)


def kv_cache_check(gen):
    """一层注意力（4 个头）：整段一次算 vs 一个 token 一个 token 地生成、只缓存 K 和 V。"""
    T_, H_, D_ = 12, 4, 8
    x = torch.randn(T_, H_ * D_, generator=gen, dtype=DT)
    Wq, Wk, Wv = (torch.randn(H_ * D_, H_ * D_, generator=gen, dtype=DT) / math.sqrt(H_ * D_) for _ in range(3))
    heads = lambda t: t.view(-1, H_, D_).transpose(0, 1)                   # [头, token, D]
    pos = torch.arange(T_)
    q, k, v = rope(heads(x @ Wq), pos), rope(heads(x @ Wk), pos), heads(x @ Wv)
    full = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    k_cache, v_cache, outs = [], [], []
    for t in range(T_):                                                    # 生成：每步只有 1 个新 query
        xt = x[t:t + 1]
        qt = rope(heads(xt @ Wq), pos[t:t + 1])
        k_cache.append(rope(heads(xt @ Wk), pos[t:t + 1]))                # 新 token 的 K、V 追加进缓存
        v_cache.append(heads(xt @ Wv))
        outs.append(F.scaled_dot_product_attention(qt, torch.cat(k_cache, 1), torch.cat(v_cache, 1)))
    print(f"因果注意力：逐个生成、只缓存 K 和 V vs 整段一次算  最大差 {(torch.cat(outs, 1) - full).abs().max():.1e}")
    # 没有因果掩码时，新来的 token 会改变前面所有位置的输出，缓存就失效了
    bi_short = F.scaled_dot_product_attention(q[:, :-1], k[:, :-1], v[:, :-1])
    bi_long = F.scaled_dot_product_attention(q, k, v)
    print(f"双向注意力：多来 1 个 token，前面 {T_ - 1} 个位置的输出最多变了 {(bi_long[:, :-1] - bi_short).abs().max():.2f}")
    return q, k, v


def kv_order_check(q, k, v, gen):
    """缓存里的 K、V 换个顺序存放，结果不变：位置已经由 RoPE 写进了 K，求和 Σ_j 本身不在乎顺序。"""
    perm = torch.randperm(k.shape[1], generator=gen)
    q_new = q[:, -1:]                                                      # 最新的 query，能看见全部缓存
    a = F.scaled_dot_product_attention(q_new, k, v)
    b = F.scaled_dot_product_attention(q_new, k[:, perm], v[:, perm])
    print(f"把缓存里的 {k.shape[1]} 个 K、V 打乱顺序存放：输出最大差 {(a - b).abs().max():.1e}")
# endregion kv-why


# ---------------------------------------------------------------------------
# 第二部分：4 个进程扮演 4 张卡
P, B, T, H, HKV, HD = 4, 2, 32, 8, 8, 16
DM = H * HD


def reference(seed):
    """一张卡上的完整计算，作为标准答案。所有进程用同一个种子，所以拿到同样的输入和权重。"""
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(B, T, DM, generator=g, dtype=DT)
    Wq, Wk, Wv, Wo = (torch.randn(DM, DM, generator=g, dtype=DT) / math.sqrt(DM) for _ in range(4))
    split = lambda t: t.view(B, T, H, HD).transpose(1, 2)
    q, k, v = split(x @ Wq), split(x @ Wk), split(x @ Wv)
    o = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    y = o.transpose(1, 2).reshape(B, T, DM) @ Wo
    return x, (Wq, Wk, Wv, Wo), (q, k, v), y


# region tensor-parallel
def tensor_parallel(rank, seed):
    """Megatron 式：W_Q、W_K、W_V 按列切（每张卡拿 H/P 个头），W_O 按行切；
    每张卡算自己那几个头的完整注意力，乘自己那几行 W_O，得到输出的一个“加数”，最后 all_reduce 求和。"""
    x, (Wq, Wk, Wv, Wo), _, y_ref = reference(seed)
    hp = H // P
    cols = slice(rank * hp * HD, (rank + 1) * hp * HD)            # 本卡负责的头对应的列
    split = lambda t: t.view(B, T, hp, HD).transpose(1, 2)
    q, k, v = split(x @ Wq[:, cols]), split(x @ Wk[:, cols]), split(x @ Wv[:, cols])
    o = F.scaled_dot_product_attention(q, k, v, is_causal=True)  # 这几个头的注意力，完全不用通信
    y = o.transpose(1, 2).reshape(B, T, hp * HD) @ Wo[cols, :]   # 分块矩阵乘法里的一项
    dist.all_reduce(y)                                           # 求和：唯一的一次通信
    return (y - y_ref).abs().max().item()
# endregion tensor-parallel


# region ulysses
def ulysses(rank, seed):
    """DeepSpeed-Ulysses：每张卡原本拿 T/P 个 token 的全部头；一次 all_to_all 变成拿全部 token 的 H/P 个头，
    各自做完整的注意力，再一次 all_to_all 换回来。all_to_all 就是跨卡的“token 维与头维互换”。"""
    _, _, (q, k, v), _ = reference(seed)
    o_ref = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    tp, hp = T // P, H // P
    mine = slice(rank * tp, (rank + 1) * tp)
    local = [t[:, :, mine] for t in (q, k, v)]                   # 本卡：[B, H, T/P, HD]，按序列切

    def seq_to_head(t):                                          # [B, H, T/P, HD] → [B, H/P, T, HD]
        send = [c.contiguous() for c in t.chunk(P, dim=1)]       # 第 r 份头发给第 r 张卡
        recv = [torch.empty_like(send[0]) for _ in range(P)]     # 从每张卡收它那段 token
        dist.all_to_all(recv, send)
        return torch.cat(recv, dim=2)

    def head_to_seq(t):                                          # 反过来
        send = [c.contiguous() for c in t.chunk(P, dim=2)]
        recv = [torch.empty_like(send[0]) for _ in range(P)]
        dist.all_to_all(recv, send)
        return torch.cat(recv, dim=1)

    qh, kh, vh = (seq_to_head(t) for t in local)                 # 现在每张卡看得到全部 T 个 token
    oh = F.scaled_dot_product_attention(qh, kh, vh, is_causal=True)
    o = head_to_seq(oh)                                          # 回到按序列切：[B, H, T/P, HD]
    return (o - o_ref[:, :, mine]).abs().max().item()
# endregion ulysses


# region ring
def chunks_of(rank, zigzag):
    """本卡负责哪些 token。连续切：第 r 段；之字形（Llama 3 的做法）：把序列切成 2P 段，拿第 r 段和第 2P-1-r 段。"""
    if not zigzag:
        n = T // P
        return list(range(rank * n, (rank + 1) * n))
    n = T // (2 * P)
    return list(range(rank * n, (rank + 1) * n)) + list(range((2 * P - 1 - rank) * n, (2 * P - rank) * n))


def ring(rank, seed, zigzag):
    """Ring Attention：Q 留在本卡，K、V 块沿环转一圈；每收到一块就算一次“半成品”，用 ⊕ 合进来。
    因果掩码按全局位置判断；整块都在未来的，直接跳过（这就是负载不均的来源）。"""
    _, _, (q, k, v), _ = reference(seed)
    o_ref = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    idx = torch.tensor(chunks_of(rank, zigzag))
    q_loc = q[:, :, idx]
    kv = torch.cat([k[:, :, idx], v[:, :, idx]], dim=-1).contiguous()
    kv_pos = idx.clone()
    acc, work = None, 0
    for step in range(P):
        src = (rank - step) % P                                  # 这一步手上的是第 src 张卡的 K、V
        mask = idx[:, None] >= kv_pos[None, :]                   # 全局位置上的因果关系
        if mask.any():
            work += int(mask.sum())                              # 记下真正要算的分数个数
            blk = partial(q_loc, kv[..., :HD], kv[..., HD:], mask)
            acc = blk if acc is None else merge(acc, blk)
        if step < P - 1:                                         # 把手上的块传给下一张卡，同时从上一张收
            nxt = torch.empty_like(kv)
            nxt_pos = torch.empty_like(kv_pos)
            reqs = [dist.isend(kv, (rank + 1) % P), dist.irecv(nxt, (rank - 1) % P)]
            reqs += [dist.isend(kv_pos, (rank + 1) % P), dist.irecv(nxt_pos, (rank - 1) % P)]
            for r_ in reqs:
                r_.wait()
            kv, kv_pos = nxt, nxt_pos
    return (acc[2] - o_ref[:, :, idx]).abs().max().item(), work
# endregion ring


# region kv-shard
def kv_decode(rank, seed):
    """推理时多卡怎样放 KV 缓存：已有 T 个 token 的缓存，现在生成第 T+1 个 token。
    按头切（张量并行）：每张卡存 H/P 个头的全部 token；按序列切：每张卡存全部头的 T/P 个 token，
    各自算出 (m, ℓ, o) 半成品，收齐以后用 ⊕ 合并（就是 Flash-Decoding 的跨卡版本）。"""
    _, _, (q, k, v), _ = reference(seed)
    q_new, k_c, v_c = q[:, :, -1:], k, v                                  # 最后一个位置当作“新 token”
    ref = F.scaled_dot_product_attention(q_new, k_c, v_c)
    hp, tp = H // P, T // P
    # 按头切：每张卡只用自己那几个头的缓存，头之间不通信
    heads = slice(rank * hp, (rank + 1) * hp)
    by_head = F.scaled_dot_product_attention(q_new[:, heads], k_c[:, heads], v_c[:, heads])
    err_head = (by_head - ref[:, heads]).abs().max().item()
    # 按序列切：每张卡存一段 token 的缓存，query 广播给所有卡
    toks = slice(rank * tp, (rank + 1) * tp)
    m, l, o = partial(q_new, k_c[:, :, toks], v_c[:, :, toks])
    packed = torch.cat([m, l, o], dim=-1)
    allp = [torch.empty_like(packed) for _ in range(P)]
    dist.all_gather(allp, packed)                                         # 每张卡只发出 2 + HD 个数（每头）
    acc = None
    for t_ in allp:
        blk = (t_[..., :1], t_[..., 1:2], t_[..., 2:])
        acc = blk if acc is None else merge(acc, blk)
    err_seq = (acc[2] - ref).abs().max().item()
    cache_per_card = {"按头切": 2 * hp * T * HD, "按序列切": 2 * H * tp * HD}
    return err_head, err_seq, cache_per_card
# endregion kv-shard


def worker(rank, seed, out):
    os.environ.update(MASTER_ADDR="127.0.0.1", MASTER_PORT="29533")
    torch.set_num_threads(1)
    dist.init_process_group("gloo", rank=rank, world_size=P)
    res = {"tp": tensor_parallel(rank, seed), "ulysses": ulysses(rank, seed)}
    res["ring"], res["ring_work"] = ring(rank, seed, zigzag=False)
    res["zigzag"], res["zigzag_work"] = ring(rank, seed, zigzag=True)
    res["kv_head"], res["kv_seq"], res["kv_cache"] = kv_decode(rank, seed)
    gathered = [None] * P
    dist.all_gather_object(gathered, res)
    if rank == 0:
        out.update({"ranks": gathered})
        Path(os.environ["ATTN_PAR_OUT"]).write_text(json.dumps(gathered), encoding="utf-8")
    dist.destroy_process_group()


# region comm
def comm_table():
    """一层注意力前向，每张卡要收发多少字节（BF16），P = 8，上下文 128K。
    模型形状取 Llama 3 70B：宽 8192，64 个 query 头、8 个 KV 头、每头 128 维，batch 1。
    环形 all-reduce 每张卡收发 2(P-1)/P 倍数据量；all_to_all 每张卡收发 (P-1)/P 倍自己手上的数据；
    Ring 每步把本卡的 K、V 块传出去，共 P-1 步。只算注意力这一层，不算前馈层，也不算反向。"""
    Pn, L, d, hq, hkv, hd, by = 8, 131072, 8192, 64, 8, 128, 2
    rows = []
    act = L * d * by                                              # 一份 [L, d] 的激活
    rows.append(("张量并行（按头切）", 2 * (Pn - 1) / Pn * act, "输出 all-reduce 一次；卡再多，每张卡收发的量也几乎不减"))
    q_loc, kv_loc = L / Pn * hq * hd * by, 2 * L / Pn * hkv * hd * by
    rows.append(("Ulysses（序列 ↔ 头）", (Pn - 1) / Pn * (2 * q_loc + kv_loc),
                 "Q、K、V 换一次、输出换回一次；要求头数能被 P 整除（这里 KV 头 8 个，P 最多 8）"))
    rows.append(("Ring（K、V 沿环转）", (Pn - 1) * kv_loc, "可以和计算重叠；每步要算的块足够大才藏得住"))
    rows.append(("all-gather K、V（Llama 3）", (Pn - 1) * kv_loc, "先收齐全部 K、V 再算；GQA 让 K、V 各只有 Q 的 1/8"))
    for name, b, note in rows:
        print(f"{name:<20} 每张卡约 {b / 2 ** 30:6.2f} GiB   {note}")
    # Ring 能不能把通信藏在计算后面：每一步，本卡要算 (L/P)² 个分数（因果时平均一半），收发一块 K、V。
    flops = 4 * (L / Pn) ** 2 * hq * hd / 2                      # 打分 + 加权求和；之字形分法下每一步恰好算一半
    t_compute = flops / 989e12 / 0.5                              # H100 BF16 峰值，按 50% 利用率
    t_comm = kv_loc / 450e9                                       # NVLink 单向约 450 GB/s
    print(f"Ring 每一步：计算约 {t_compute * 1e3:.2f} ms，传一块 K、V 约 {t_comm * 1e3:.2f} ms"
          f"（计算是通信的 {t_compute / t_comm:.0f} 倍，藏得住）")
    return rows
# endregion comm


# region intensity
def intensity():
    """算术强度 = 运算次数 ÷ 读写显存的字节数。时间 ≈ max(运算 ÷ 算力, 字节 ÷ 带宽)：哪一项大，就受哪一项限制。
    按 H100 SXM 的公开参数：BF16 稠密算力 989 TFLOPS，显存带宽 3.35 TB/s，拐点约 295 次运算/字节。"""
    peak, bw, by = 989e12, 3.35e12, 2
    print(f"H100：算力 ÷ 带宽 = {peak / bw:.0f} 次运算/字节；低于它受带宽限制，高于它受算力限制")
    # 1. 矩阵乘法：n×n 乘 n×n，运算 2n³，至少读写 3n² 个数——n 越大，每个数被用的次数越多
    for n in (64, 512, 4096):
        ops, bytes_ = 2 * n ** 3, 3 * n * n * by
        print(f"  {n:>4}×{n:<4} 矩阵乘：{ops / bytes_:7.0f} 次运算/字节  "
              f"{'受算力限制' if ops / bytes_ > peak / bw else '受带宽限制'}")
    # 2. 一个头的注意力，T 个 token、每头 d 维：逐步写回显存 vs 融合成一个内核（S、P 只在片上）
    T, d = 8192, 128
    ops = 4 * T * T * d                                          # QKᵀ 与 PV 各 2T²d
    io_naive = (3 * T * d + T * T + T * T + T * T + T * T + T * d) * by   # 读 QKV、写 S、读 S 写 P、读 P、写 O
    io_fused = (3 * T * d + T * d) * by                          # 只读 Q、K、V，只写 O（理想情况）
    for name, io in (("逐步写回显存（S、P 各写一次读一次）", io_naive), ("融合成一个内核（S、P 不出片上）", io_fused)):
        t_c, t_m = ops / peak, io / bw
        print(f"  注意力 1 个头、{T} 个 token，{name}：{ops / io:6.0f} 次运算/字节，"
              f"算 {t_c * 1e6:6.1f} µs、搬 {t_m * 1e6:6.1f} µs → {'受带宽限制' if t_m > t_c else '受算力限制'}")
# endregion intensity


# region kv-size
def kv_budget():
    """把 KV 缓存的大小写成下标的乘积：2（K 和 V）× 层数 × 序列长 T × KV 头数 × 每头维度 × 字节。
    每个因子都对应一类推理优化。下面按 Llama 3 70B（80 层、8 个 KV 头、每头 128 维，BF16）算。"""
    layers, hkv, hd, by = 80, 8, 128, 2
    per_tok = 2 * layers * hkv * hd * by
    print(f"Llama 3 70B 每个 token 的 KV：2 × {layers} 层 × {hkv} 头 × {hd} 维 × {by} 字节 = {per_tok / 1024:.0f} KiB")
    for T_ in (8192, 131072):
        print(f"  一条 {T_:>7,} token 的序列：{per_tok * T_ / 2 ** 30:6.2f} GiB；"
              f"8 卡按头切每卡 {per_tok * T_ / 8 / 2 ** 30:5.2f} GiB")
    # 生成一个 token：要读的 KV 字节 vs 要做的注意力运算（第 1.4 章的算术强度）
    q_heads, T_ = 64, 131072
    flops = 4 * q_heads * hd * T_ * layers                               # 64 个 query 头，每个对 T 个 key 打分、加权求和
    bytes_ = per_tok * T_
    print(f"  128K 上下文生成 1 个 token：注意力 {flops / 1e9:.0f} GFLOPs，读 KV {bytes_ / 2 ** 30:.1f} GiB，"
          f"每字节 {flops / bytes_:.0f} 次运算（H100 的拐点约 295）")
    pre = 4 * q_heads * hd * T_ * T_ / 2 * layers                         # 预填充：T 个 query 一起算，因果约一半
    print(f"  同样 128K 的预填充：注意力约 {pre / 1e15:.0f} PFLOPs，KV 本身同样约 {bytes_ / 2 ** 30:.1f} GiB，"
          f"按 KV 的大小算每字节约 {pre / bytes_:,.0f} 次运算")
# endregion kv-size


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path, default=None)
    args = parser.parse_args()
    torch.set_num_threads(1)
    gen = torch.Generator().manual_seed(0)
    tiny_example()
    print()
    mat = matrix_view()
    print()
    axes_check(gen)
    print()
    merge_check(gen)
    print()
    q_, k_, v_ = kv_cache_check(gen)
    kv_order_check(q_, k_, v_, gen)
    print()
    # region launch
    os.environ["ATTN_PAR_OUT"] = str(Path(os.environ.get("TMPDIR", "/tmp")) / "attention-parallel.json")
    mp.spawn(worker, args=(1, {}), nprocs=P)                       # 起 P 个进程，每个就是一张“卡”
    ranks = json.loads(Path(os.environ["ATTN_PAR_OUT"]).read_text(encoding="utf-8"))
    print(f"{P} 张卡，{H} 个头，{T} 个 token：")
    print(f"张量并行（每卡 {H // P} 个头，all_reduce）    与一张卡算的最大差 {max(r['tp'] for r in ranks):.1e}")
    print(f"Ulysses（两次 all_to_all）               与一张卡算的最大差 {max(r['ulysses'] for r in ranks):.1e}")
    print(f"Ring Attention（连续切）                与一张卡算的最大差 {max(r['ring'] for r in ranks):.1e}")
    print(f"Ring Attention（之字形切）              与一张卡算的最大差 {max(r['zigzag'] for r in ranks):.1e}")
    print("因果掩码下每张卡真正要算的分数个数：")
    print("  连续切：  " + "  ".join(f"卡{i} {r['ring_work']:>4}" for i, r in enumerate(ranks)))
    print("  之字形切：" + "  ".join(f"卡{i} {r['zigzag_work']:>4}" for i, r in enumerate(ranks)))
    c = ranks[0]["kv_cache"]
    print(f"解码 1 个新 token，KV 缓存按头切   与一张卡算的最大差 {max(r['kv_head'] for r in ranks):.1e}"
          f"（每卡存 {c['按头切']} 个数）")
    print(f"解码 1 个新 token，KV 缓存按序列切 与一张卡算的最大差 {max(r['kv_seq'] for r in ranks):.1e}"
          f"（每卡存 {c['按序列切']} 个数，合并只传 m、ℓ、o）")
    # endregion launch
    print()
    intensity()
    print()
    rows = comm_table()
    print()
    kv_budget()
    if args.export:
        args.export.write_text(json.dumps({"ranks": ranks, "comm": [(n, b) for n, b, _ in rows], "matrix": mat},
                                          indent=1, ensure_ascii=False), encoding="utf-8")
        print("wrote", args.export)
