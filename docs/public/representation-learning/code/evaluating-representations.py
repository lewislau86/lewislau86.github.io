# %% [markdown]
# # 怎样判断表征是否有用
# 同分布测试与相关性反转测试，能对同一表示给出完全不同的判断。
# 运行：python evaluating-representations.py
# 正文：https://lewislau86.github.io/representation-learning/evaluating-representations

# %% [markdown]
# ## 入门手算：只用验证损失选择更新数
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(candidates):
    train_x = torch.tensor([-2.,-1.,1.,2.], dtype=torch.float64)
    train_y = (train_x>0).double()
    validation_x = torch.tensor([-1.5,1.5], dtype=torch.float64)
    validation_y = (validation_x>0).double()
    records, weights = {}, {}
    for steps in candidates:
        w = torch.tensor(0., dtype=torch.float64, requires_grad=True)
        optimizer = torch.optim.SGD([w],lr=.1)
        for _ in range(steps):
            optimizer.zero_grad()
            loss = torch.nn.functional.binary_cross_entropy_with_logits(w*train_x,train_y)
            loss.backward()
            optimizer.step()
        with torch.no_grad():
            records[steps] = torch.nn.functional.binary_cross_entropy_with_logits(
                w*validation_x,validation_y).item()
            weights[steps] = w.detach().clone()
    selected = min(candidates,key=lambda steps:records[steps])
    # 选择结束后才读取测试；不逐候选查看测试结果。
    test_x = torch.tensor([-3.,-.5,.5,3.], dtype=torch.float64)
    accuracy = ((weights[selected]*test_x>0)==(test_x>0)).double().mean().item()
    return dict(validation_loss=records, selected_steps=selected, final_test_accuracy=accuracy)
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把候选改为 (0,10,20)，选择仍只能依据 validation_loss。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_candidates = (0,20)
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_candidates)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把候选改为 (0,10,20)，选择仍只能依据 validation_loss。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import json
import os
from pathlib import Path
import sys

import torch
import plotly.graph_objects as go

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

# region data
# 额外坐标含可翻转的捷径相关性；改变它可以检查表示是否依赖脆弱线索。
def make_data(n, seed, correlation=1):
    generator = torch.Generator().manual_seed(seed)
    y = torch.randint(0, 2, (n,), generator=generator).double()
    signed = 2 * y - 1
    signal = 0.8 * signed + torch.randn(n, generator=generator, dtype=torch.float64)
    shortcut = correlation * 3 * signed + 0.2 * torch.randn(n, generator=generator, dtype=torch.float64)
    return torch.stack((signal, shortcut), dim=1), y


def encode(x, kind):
    if kind == "signal":
        return x[:, :1]
    if kind == "shortcut":
        return x[:, 1:]
    return x  # 两个输入坐标都保留
# endregion data

# %%
# region probe
# 标准化与读出只拟合训练数据；测试标签仅用于最后计分。
def fit_probe(z, y):
    mean, std = z.mean(0), z.std(0, unbiased=False).clamp_min(1e-8)
    a = torch.cat(((z - mean) / std, torch.ones(len(z), 1)), dim=1)
    penalty = torch.eye(a.shape[1], dtype=z.dtype) * 1e-3
    penalty[-1, -1] = 0
    weight = torch.linalg.solve(a.T @ a + penalty, a.T @ (2 * y - 1))
    return mean, std, weight


def evaluate(z, y, fitted):
    mean, std, weight = fitted
    a = torch.cat(((z - mean) / std, torch.ones(len(z), 1)), dim=1)
    prediction = a @ weight > 0
    accuracy = (prediction == y.bool()).double().mean().item()
    per_class = [(prediction[y == c] == bool(c)).double().mean().item() for c in (0, 1)]
    return {"accuracy": accuracy, "balanced_accuracy": sum(per_class) / 2}


def knn_accuracy(train_z, train_y, test_z, test_y, k=5):
    # 相似度统计也只从训练集拟合；检索库不包含测试样本及其标签
    mean, std = train_z.mean(0), train_z.std(0, unbiased=False).clamp_min(1e-8)
    distance = torch.cdist((test_z - mean) / std, (train_z - mean) / std)
    neighbors = distance.topk(k, largest=False).indices
    prediction = train_y[neighbors].mean(1) >= 0.5
    return (prediction == test_y.bool()).double().mean().item()
# endregion probe

# %% [markdown]
# ## 1. 不根据域外测试修改模型
# 拟合固定表示的线性探针与 k=5 近邻分类器；超参数不做测试集搜索。
# 三个种子改变数据。这里没有可训练编码器，不能称为微调实验。

# %%
rows = {kind: [] for kind in ("signal", "shortcut", "both")}
for seed in (200, 201, 202):
    train_x, train_y = make_data(1024, seed)
    splits = {"validation": make_data(512, seed + 100),
              "id_test": make_data(1024, seed + 1000),
              "shift_test": make_data(1024, seed + 2000, correlation=-1)}
    for kind in rows:
        train_z = encode(train_x, kind)
        fitted = fit_probe(train_z, train_y)
        row = {"seed": seed, "train_accuracy": evaluate(train_z, train_y, fitted)["accuracy"]}
        for split, (x, y) in splits.items():
            metrics = evaluate(encode(x, kind), y, fitted)
            row[split] = metrics["accuracy"]
            row[split + "_balanced"] = metrics["balanced_accuracy"]
            if split != "validation":
                row[split + "_knn"] = knn_accuracy(train_z, train_y, encode(x, kind), y)
        covariance = torch.cov(train_z.T).reshape(train_z.shape[1], train_z.shape[1])
        row["covariance_rank"] = int(torch.linalg.matrix_rank(covariance).item())
        rows[kind].append(row)

for kind, records in rows.items():
    for metric in ("id_test", "shift_test", "shift_test_knn"):
        values = [r[metric] * 100 for r in records]
        print(f"{kind:8s} {metric:14s}: {sum(values)/3:.2f}% [{min(values):.2f}, {max(values):.2f}]")

# %% [markdown]
# ## 2. 检查时间标签有没有跨过边界
# 输入截止 t，标签需要 t+5。训练与验证在时刻 70 分界，训练标签必须严格早于 70。

# %%
# region time-boundary
# 标签覆盖未来区间，因此按决策时刻切分后仍需剔除标签越界的样本。
input_end = torch.arange(8, 90)
target_end = input_end + 5
naive_train = input_end < 70
safe_train = naive_train & (target_end < 70)
crossing = input_end[naive_train & ~safe_train].tolist()
assert crossing == [65, 66, 67, 68, 69]
assert (target_end[safe_train] < 70).all()
print(f"Training input endpoints removed at boundary 70: {crossing}")
# endregion time-boundary
print("Protocol: 3 data seeds; frozen features; training-only statistics and probes; k=5 fixed.")
results = {"rows": rows, "crossing_endpoints": crossing,
           "protocol": {"data_seeds": [200, 201, 202], "ridge": 1e-3, "knn_k": 5,
                        "train_n": 1024, "validation_n": 512, "test_n": 1024}}
results['reader_walkthrough'] = reader_example

# %%
figure = go.Figure()
for metric in ("id_test", "shift_test"):
    figure.add_trace(go.Bar(name=metric, x=list(rows),
                           y=[sum(r[metric] for r in rs) / len(rs) for rs in rows.values()]))
figure.update_layout(title="Same readout, different test distribution", template="plotly_white",
                     yaxis_title="accuracy", barmode="group")
if "ipykernel" in sys.modules:
    figure.show(renderer="plotly_mimetype")
if directory := os.environ.get("REPRESENTATION_OUTPUT_DIR"):
    Path(directory).mkdir(parents=True, exist_ok=True)
    (Path(directory) / "evaluating-representations.json").write_text(json.dumps(results, indent=2) + "\n")

# %% [markdown]
# ## 检查理解
# 表征满秩、同分布准确率很高，是否足以说明跨日期稳定？
# 参考答案：不够；秩描述坐标变化，同分布准确率描述当前相关性，均不保证未来关系保持。
# 这个反转机制是人为构造的压力测试，不是实际市场分布的估计。
