# 《思考与行动之间》专题八（自我改进：模型与 Agent）的实验，只用 Python 标准库
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/  第 8.3 章、第 8.10 章
#
#   python rsi-lab.py --part selftrain    # 8.3：“三个数凑目标数”上的自我训练，换四种裁判，看几轮以后涨到哪里、会不会崩（约 30 秒）
#   python rsi-lab.py --part takeoff      # 8.10：软件智能爆炸的玩具模型，参数 r 大于、等于、小于 1，以及算力瓶颈（几秒钟）
#
# 任务和第 5.3、5.4 章（reasoning-lab.py --part toy）相同：三个 1～9 的数和一个目标数，回答一个从左往右算的式子。
# 为了不依赖 torch，这里的“模型”不是 Transformer，而是 54 个候选式子上的对数线性策略：每个候选按
# （目标数的区间，运算符）、（目标数的区间，三个数的排列方式）、（运算符，排列方式）三组特征打分，共 129 个参数。
# 54 个候选可以全部列出来，所以 pass@1（正确候选的概率和）、pass@k、熵都能精确算出，不用采样估计。
# 结论只说到这个玩具支持的程度：它演示机制，不代表大模型上的数值。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import itertools
import json
import math
import random
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--part", required=True, choices=["selftrain", "takeoff"])
parser.add_argument("--export", type=Path, default=None, help="把汇总结果写进这个 JSON（按 part 合并）")
args = parser.parse_args()
EXPORT = {}


# region task
OPS = "+-*"


def evaluate(expr):
    v = int(expr[0])
    for o, d in zip(expr[1::2], expr[2::2]):
        v = v + int(d) if o == "+" else v - int(d) if o == "-" else v * int(d)
    return v


def candidates(nums):
    return [f"{p[0]}{a}{p[1]}{b}{p[2]}" for p in itertools.permutations(nums) for a in OPS for b in OPS]


def toy_problems():
    """和 reasoning-lab.py 相同：所有 (三个数, 目标) 组合，目标限 1～99，固定种子打乱，80% 训练、20% 测试。"""
    probs = []
    for nums in itertools.combinations_with_replacement(range(1, 10), 3):
        for t in sorted({evaluate(e) for e in candidates(nums)} & set(range(1, 100))):
            probs.append((nums, t))
    random.Random(0).shuffle(probs)
    cut = int(0.8 * len(probs))
    return probs[:cut], probs[cut:]
# endregion task


# region model
PERMS = list(itertools.permutations(range(3)))            # 三个数按大小排好后的 6 种摆放顺序
OPP = [a + b for a in OPS for b in OPS]                   # 9 种运算符组合


def bucket(nums, t):
    """目标数相对三个数落在哪个区间：不超过最大的数、不超过和、不超过两大数之积、不超过三数之积、更大（按顺序取第一个满足的）。"""
    a, b, c = nums
    for i, lim in enumerate((c, a + b + c, b * c, a * b * c)):
        if t <= lim:
            return i
    return 4


def features(nums, t):
    """每个候选式子激活三个特征（下标），返回 54 个 (式子, [三个特征下标])。"""
    k = bucket(nums, t)
    out = []
    for pi, p in enumerate(PERMS):
        for oi, ops in enumerate(OPP):
            expr = f"{nums[p[0]]}{ops[0]}{nums[p[1]]}{ops[1]}{nums[p[2]]}"
            out.append((expr, [k * 9 + oi, 45 + k * 6 + pi, 75 + oi * 6 + pi]))
    return out


N_FEAT = 45 + 30 + 54


def probs_of(w, feats):
    z = [sum(w[j] for j in f) for _, f in feats]
    m = max(z)
    e = [math.exp(x - m) for x in z]
    s = sum(e)
    return [x / s for x in e]


def sgd_step(w, feats, chosen, lr):
    """对一个被接受的样本做一步最大似然：梯度 = 被选候选的特征 − 当前策略下的特征期望。"""
    p = probs_of(w, feats)
    for j in feats[chosen][1]:
        w[j] += lr
    for pi, (_, f) in zip(p, feats):
        for j in f:
            w[j] -= lr * pi
# endregion model


# region measure
def measure(w, probs, k=64):
    """精确计算测试集上的 pass@1、pass@k、平均熵，以及“所有题都答同一种运算”的程度（最常见运算符组合的概率）。"""
    p1 = pk = ent = 0.0
    op_mass = [0.0] * 9
    for nums, t in probs:
        feats = features(nums, t)
        p = probs_of(w, feats)
        q = sum(pi for pi, (e, _) in zip(p, feats) if evaluate(e) == t)
        p1 += q
        pk += 1 - (1 - q) ** k
        ent += -sum(pi * math.log(pi) for pi in p if pi > 0)
        for i, pi in enumerate(p):
            op_mass[i % 9] += pi
    n = len(probs)
    return {"pass1": p1 / n, f"pass{k}": pk / n, "entropy": ent / n, "top_op": max(op_mass) / n}
# endregion measure


# region selftrain
def judge(kind, nums, t, samples, rng):
    """裁判决定接受哪些样本。
    true：算对才收。fpX：算错的也以概率 X 随机收下（随机的噪声）。
    range：算出的值落在目标的 0.5～1.5 倍之间就收（有系统性漏洞的宽松裁判，模型的特征“看得见”这个漏洞）。
    sc：不看目标，和多数样本算出的值一样就收（自洽，相当于没有外部答案的多数投票）。"""
    if kind == "true":
        return [s for s in samples if evaluate(s[0]) == t]
    if kind.startswith("fp"):
        eps = float(kind[2:])
        return [s for s in samples if evaluate(s[0]) == t or rng.random() < eps]
    if kind == "range":
        return [s for s in samples if 0.5 * t <= evaluate(s[0]) <= 1.5 * t]
    if kind == "sc":
        vals = [evaluate(s[0]) for s in samples]
        major = max(set(vals), key=vals.count)          # 平票时按集合的遍历顺序取一个：确定、可复现，但有偏
        return [s for s, v in zip(samples, vals) if v == major]
    raise ValueError(kind)


def self_train(kind, seed, base, train, test, rounds=24, per_round=600, k=8, lr=0.05):
    """每轮：抽一批训练题，每题采 k 个式子，裁判挑出接受的，用它们做最大似然更新（从上一轮的模型接着训）。"""
    rng = random.Random(seed)
    w = list(base)
    log = [dict(round=0, accepted=None, precision=None, **measure(w, test))]
    for r in range(1, rounds + 1):
        batch = rng.sample(train, per_round)
        data = []
        for nums, t in batch:
            feats = features(nums, t)
            p = probs_of(w, feats)
            idx = rng.choices(range(len(feats)), weights=p, k=k)
            got = judge(kind, nums, t, [(feats[i][0], i) for i in idx], rng)
            data += [(feats, i, evaluate(feats[i][0]) == t) for _, i in got]
        rng.shuffle(data)
        for feats, i, _ in data:
            sgd_step(w, feats, i, lr)
        prec = sum(ok for *_, ok in data) / len(data) if data else None
        log.append(dict(round=r, accepted=len(data) / (per_round * k), precision=prec, **measure(w, test)))
    return log


def make_base(train, n=60, seed=0, lr=0.05, epochs=2):
    """“预训练”出一个弱基础模型：只看 60 道题的一个正确答案。"""
    rng = random.Random(seed)
    w = [0.0] * N_FEAT
    shots = rng.sample(train, n)
    for _ in range(epochs):
        for nums, t in shots:
            feats = features(nums, t)
            ok = [i for i, (e, _) in enumerate(feats) if evaluate(e) == t]
            sgd_step(w, feats, rng.choice(ok), lr)
    return w

# endregion selftrain


def part_selftrain():
    train, test = toy_problems()
    print(f"训练题 {len(train)} 道，测试题 {len(test)} 道；每题 54 个候选式子")
    uniform = measure([0.0] * N_FEAT, test)
    base = make_base(train)
    b = measure(base, test)
    print(f"均匀随机：  pass@1 {uniform['pass1']:.3f}  pass@64 {uniform['pass64']:.3f}")
    print(f"基础模型：  pass@1 {b['pass1']:.3f}  pass@64 {b['pass64']:.3f}  熵 {b['entropy']:.2f}")

    kinds = ["true", "fp0.1", "range", "sc"]
    names = {"true": "真裁判", "fp0.1": "随机噪声 10%", "range": "宽松裁判", "sc": "自洽"}
    # region selftrain-run
    res = {kind: [self_train(kind, seed, base, train, test) for seed in (1, 2, 3)] for kind in kinds}
    # endregion selftrain-run
    show = list(range(0, 25, 3))
    avg = lambda kind, r, key: sum(log[r][key] for log in res[kind]) / 3
    rng_ = lambda kind, r, key: (min(log[r][key] for log in res[kind]), max(log[r][key] for log in res[kind]))
    print()
    print("测试集 pass@1（真实的正确率，3 个种子平均）；第 0 轮是基础模型")
    print("轮次          " + "".join(f"{r:>7d}" for r in show))
    for kind in kinds:
        print(f"{names[kind]:<10s}" + "".join(f"{avg(kind, r, 'pass1'):7.3f}" for r in show))
    print()
    print("裁判眼里的通过率（每轮被收下的样本占全部样本的比例）")
    print("轮次          " + "".join(f"{r:>7d}" for r in show[1:]))
    for kind in kinds:
        print(f"{names[kind]:<10s}" + "".join(f"{avg(kind, r, 'accepted'):7.3f}" for r in show[1:]))
    print()
    print("第 24 轮（3 个种子平均）")
    print(f"{'裁判':<10s}{'pass@1':>8s}{'范围':>14s}{'pass@64':>9s}{'熵':>7s}{'收下的样本里真对的':>12s}")
    for kind in kinds:
        lo, hi = rng_(kind, 24, "pass1")
        print(f"{names[kind]:<10s}{avg(kind, 24, 'pass1'):8.3f}   {lo:.3f}–{hi:.3f}{avg(kind, 24, 'pass64'):9.3f}{avg(kind, 24, 'entropy'):7.2f}{avg(kind, 24, 'precision'):12.1%}")
    peak = max(range(25), key=lambda r: avg("range", r, "pass1"))
    print(f"宽松裁判：pass@1 在第 {peak} 轮最高（{avg('range', peak, 'pass1'):.3f}），之后裁判通过率继续涨，真实正确率往下走")
    g = [avg("true", r, "pass1") - avg("true", r - 1, "pass1") for r in range(1, 25)]
    print("真裁判每一轮 pass@1 的增量（前 8 轮）：" + "  ".join(f"{x:+.3f}" for x in g[:8]))
    EXPORT["selftrain"] = {"uniform": uniform, "base": b, "n_test": len(test), "res": res}


# region takeoff
def takeoff(r, feedback=True, compute_cap=None, years=6.0, dt=1e-4):
    """软件水平 S = C^r，C 是累计研发投入（起点 C = 1，S = 1）。
    研发投入的速率 = 人（固定为 1）+ AI；有反馈时 AI 的研发劳动与软件水平成正比（起点和人一样多），无反馈时 AI 不参与。
    compute_cap 不为空时，研发还要算力，算力固定：有效投入 = 1 / (1/劳动 + 1/compute_cap)，两者缺一不可。
    返回 [(年份, 软件翻倍的次数 log2 S)]，翻倍超过 60 次记为“爆炸”。"""
    C, t, out, mark = 1.0, 0.0, [(0.0, 0.0)], 1.0
    while t < years - 1e-12:
        S = C ** r
        labor = 1.0 + (S if feedback else 0.0)
        rate = labor if compute_cap is None else 1.0 / (1.0 / labor + 1.0 / compute_cap)
        C += rate * dt
        t += dt
        if r * math.log2(C) > 60:
            out.append((t, float("inf")))
            return out
        if t >= mark - 1e-9:
            out.append((mark, r * math.log2(C)))
            mark += 1.0
    return out


def blowup_year(r):
    tr = takeoff(r, years=20.0)
    return tr[-1][0] if tr[-1][1] == float("inf") else None
# endregion takeoff


def show(title, kw):
    print(title)
    print("年份          " + "".join(f"{y:>7d}" for y in range(0, 7)))
    rows = {}
    for r in (0.5, 1.0, 1.5, 3.0):
        tr = takeoff(r, **kw)
        rows[str(r)] = tr
        vals = dict((round(a), b) for a, b in tr if a == round(a))
        cells = []
        for y in range(0, 7):
            v = vals.get(y, float("inf"))
            cells.append("   爆炸" if v == float("inf") else f"{v:7.1f}")
        print(f"r = {r:<4}      " + "".join(cells))
    print()
    return rows


def part_takeoff():
    res = {}
    res["none"] = show("软件翻倍的次数（log2 S）：只有人在做研发，投入速率固定为 1", dict(feedback=False))
    res["feedback"] = show("AI 参与研发，研发劳动 = 人 1 + AI（与软件水平成正比，起点也是 1）", dict(feedback=True))
    res["capped"] = show("AI 参与研发，但实验算力固定，有效投入最多是人的 10 倍", dict(feedback=True, compute_cap=10.0))
    for r in (1.5, 3.0):
        print(f"r = {r}：AI 参与、没有算力瓶颈时，约第 {blowup_year(r):.2f} 年翻倍次数超过 60（有限时间内“爆炸”）")
    EXPORT["takeoff"] = res


{"selftrain": part_selftrain, "takeoff": part_takeoff}[args.part]()

if args.export:
    old = json.loads(args.export.read_text()) if args.export.exists() else {}
    old.update(json.loads(json.dumps(EXPORT, default=lambda x: None).replace("Infinity", "null")))
    args.export.write_text(json.dumps(old, ensure_ascii=False, indent=1))
