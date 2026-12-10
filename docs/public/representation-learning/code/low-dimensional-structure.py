# %% [markdown]
# # 低维结构与 PCA
# 高方差干扰、低方差信号：重构最重要的方向是否也能预测标签？
# 运行：python low-dimensional-structure.py
# 正文：https://lewislau86.github.io/representation-learning/low-dimensional-structure

# %% [markdown]
# ## 入门手算：投影一组三点再重构
# 先读正文的入门例子，写下预期输出，再运行函数定义与下一格。
# 这是确定性机制演示；后面的完整实验仍按本章原来的数据、批次与评价协议执行。

# %%
# region walkthrough
import json
import torch

torch.set_num_threads(1)
def reader_walkthrough(axis):
    x = torch.tensor([[1.,0.],[0.,1.],[-1.,-1.]], dtype=torch.float64)
    mean = x.mean(0)
    direction = torch.tensor(axis, dtype=x.dtype)
    assert direction.norm() > 0
    direction = direction/direction.norm()
    coordinates = (x-mean) @ direction
    reconstructed = coordinates[:,None]*direction + mean
    covariance = (x-mean).T @ (x-mean)/(len(x)-1)
    eigenvalues = torch.linalg.eigvalsh(covariance)
    return dict(mean=mean.tolist(), covariance=covariance.tolist(), eigenvalues=eigenvalues.tolist(),
                coordinates=coordinates.tolist(), reconstruction=reconstructed.tolist(),
                elementwise_mse=(reconstructed-x).square().mean().item())
# endregion walkthrough

# %% [markdown]
# ## 运行与修改
# 先用默认参数核对手算，然后只改下面这一处参数：把 axis 改为 (0.,1.) 或 (1.,1.)，先预测重构误差。
# 函数内使用局部变量；重复运行这一格不会更新后面的实验模型。

# %%
reader_axis = (1.,0.)
reader_rng_before = torch.get_rng_state().clone()
reader_example = reader_walkthrough(reader_axis)
assert torch.equal(reader_rng_before, torch.get_rng_state()), '入门示范不得改变全局 RNG'
print('入门核对：' + json.dumps(reader_example, ensure_ascii=False, sort_keys=True))

# %% [markdown]
# ## 解释结果，再进入完整实验
# 把 axis 改为 (0.,1.) 或 (1.,1.)，先预测重构误差。
# 请写下：改变的输入或参数、实际数值变化、这项变化能支持的结论。
# 只读二维图不能代替留出指标；完整实验中的训练/验证/测试与预算继续分别报告。
# 接下来的 imports 与工具函数为完整实验准备环境；正文 region 片段和本 notebook 同源。

# %%
import json
import math
import os
from pathlib import Path
import sys

import torch
import plotly.graph_objects as go

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

# region data
# 高方差坐标与标签信号有意分离，用来检验“方差大”和“任务有用”的区别。
angle = math.pi / 4
rotation = torch.tensor([[math.cos(angle), -math.sin(angle)],
                         [math.sin(angle), math.cos(angle)]], dtype=torch.float64)


def make_data(n, seed):
    generator = torch.Generator().manual_seed(seed)
    latent = torch.randn(n, 2, generator=generator, dtype=torch.float64)
    latent = latent * torch.tensor([6., 0.4], dtype=torch.float64)
    x = latent @ rotation.T
    y = (latent[:, 1] > 0).to(torch.float64)
    return x, y
# endregion data

# %%
# region pca
# 只在训练集拟合中心和主轴；测试投影复用这组参数。
def fit_pca(x):
    # 中心化和 SVD 只拟合传入训练数据；主轴存下后用于留出数据。
    mean = x.mean(0)
    _, singular_values, vh = torch.linalg.svd(x - mean, full_matrices=False)
    variance = singular_values.square() / (x.shape[0] - 1)
    return mean, vh, variance / variance.sum()


def project(x, mean, vh, k):
    return (x - mean) @ vh[:k].T


def reconstruct(z, mean, vh):
    return z @ vh[:z.shape[1]] + mean
# endregion pca

# %% [markdown]
# ## 1. 冻结投影，给每种表示同一种读出
# 线性探针使用平方损失的岭回归解，阈值为零；它不是逻辑回归。
# 探针的标准化和权重都只由训练样本拟合。

# %%
# region probe
# 冻结 PCA 后拟合带偏置的线性读出，标签只用于读出训练。
def probe_accuracy(train_z, train_y, test_z, test_y):
    mean = train_z.mean(0)
    std = train_z.std(0, unbiased=False).clamp_min(1e-8)
    a = torch.cat(((train_z - mean) / std, torch.ones(len(train_z), 1)), dim=1)
    b = torch.cat(((test_z - mean) / std, torch.ones(len(test_z), 1)), dim=1)
    penalty = torch.eye(a.shape[1], dtype=a.dtype) * 1e-3
    penalty[-1, -1] = 0
    weight = torch.linalg.solve(a.T @ a + penalty, a.T @ (2 * train_y - 1))
    return ((b @ weight > 0) == test_y.bool()).double().mean().item()
# endregion probe

# %%
records = []
example = None
for seed in (100, 101, 102):
    x_train, y_train = make_data(1024, seed)
    x_test, y_test = make_data(1024, seed + 1000)
    mean, vh, ratio = fit_pca(x_train)
    row = {"seed": seed, "pc1_variance": ratio[0].item()}
    for k in (1, 2):
        train_z, test_z = project(x_train, mean, vh, k), project(x_test, mean, vh, k)
        restored = reconstruct(test_z, mean, vh)
        row[f"pca{k}_mse"] = (restored - x_test).square().mean().item()
        row[f"pca{k}_accuracy"] = probe_accuracy(train_z, y_train, test_z, y_test)
    records.append(row)
    if example is None:
        example = {"x": x_test[:160].tolist(), "y": y_test[:160].tolist(),
                   "mean": mean.tolist(), "axes": vh.tolist(), "variance_ratio": ratio.tolist()}
    torch.testing.assert_close(reconstruct(project(x_test, mean, vh, 2), mean, vh), x_test)
    assert row["pca1_mse"] >= row["pca2_mse"]

for key in ("pc1_variance", "pca1_accuracy", "pca2_accuracy"):
    values = [r[key] * 100 for r in records]
    print(f"{key}: {sum(values)/3:.2f}% [{min(values):.2f}, {max(values):.2f}]")
values = [r["pca1_mse"] for r in records]
print(f"pca1 test elementwise MSE: {sum(values)/3:.6f} [{min(values):.6f}, {max(values):.6f}]")
print("PCA2 reconstructs both coordinates: verified")
print("Protocol: 3 data seeds; PCA and ridge probe fitted on training only; no iterative training.")
results = {"rows": records, "example": example,
           "protocol": {"data_seeds": [100, 101, 102], "train_n": 1024, "test_n": 1024,
                        "ridge": 1e-3, "latent_scales": [6.0, 0.4]}}
results['reader_walkthrough'] = reader_example

# %%
figure = go.Figure()
for label in (0, 1):
    points = [p for p, y in zip(example["x"], example["y"]) if y == label]
    figure.add_trace(go.Scatter(x=[p[0] for p in points], y=[p[1] for p in points],
                               mode="markers", name=f"class {label}"))
figure.update_layout(title="High variance is not label information", template="plotly_white",
                     xaxis_title="x1", yaxis_title="x2", yaxis_scaleanchor="x")
if "ipykernel" in sys.modules:
    figure.show(renderer="plotly_mimetype")
if directory := os.environ.get("REPRESENTATION_OUTPUT_DIR"):
    Path(directory).mkdir(parents=True, exist_ok=True)
    (Path(directory) / "low-dimensional-structure.json").write_text(json.dumps(results, indent=2) + "\n")

# %% [markdown]
# ## 检查理解
# 保留 99% 方差为什么仍可能丢失标签？
# 参考答案：方差按输入重构定义，本实验的标签取决于低方差的第二个潜在坐标。
# 练习：交换两维生成尺度，重新报告两项指标；不要只看散点图。
