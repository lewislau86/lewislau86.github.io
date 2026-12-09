# %% [markdown]
# # 向量空间、距离与相似度
# 一个可手算的近邻实验：方向和长度都可能改变检索结果。
# 运行：python geometry-and-similarity.py
# 正文：https://lewislau86.github.io/representation-learning/geometry-and-similarity

# %%
import json
import os
from pathlib import Path
import sys

import torch
from torch.nn import functional as F
import plotly.graph_objects as go

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

# region metrics
query = torch.tensor([[1.0, 0.0]], dtype=torch.float64)  # [查询数, 维度]
items = torch.tensor([[0.9, 0.1], [10.0, 4.0], [0.6, 0.8]], dtype=torch.float64)
names = ["A", "B", "C"]
dot = query @ items.T
distance = torch.cdist(query, items)
unit_query = F.normalize(query, dim=1)
unit_items = F.normalize(items, dim=1)
cosine = unit_query @ unit_items.T
unit_distance = torch.cdist(unit_query, unit_items)
# endregion metrics
print("candidate | dot | euclidean | cosine")
for i, name in enumerate(names):
    print(f"{name} | {dot[0, i]:.4f} | {distance[0, i]:.4f} | {cosine[0, i]:.4f}")
for name, score, descending in (("dot", dot, True), ("euclidean", distance, False),
                                ("cosine", cosine, True)):
    order = torch.argsort(score[0], descending=descending).tolist()
    print(f"{name} ranking: {' > '.join(names[i] for i in order)}")

# %% [markdown]
# ## 1. 验证单位球面上的关系
# 对非零向量，单位长度后，平方欧氏距离 = 2 - 2 × 余弦相似度。
# eps 保护的是数值计算；零向量本身没有可解释的方向。

# %%
# region checks
torch.testing.assert_close(unit_distance.square(), 2 - 2 * cosine)
scaled = items * torch.tensor([[7.0], [0.2], [3.0]], dtype=items.dtype)
torch.testing.assert_close(cosine, unit_query @ F.normalize(scaled, dim=1).T)
identity_ok = torch.allclose(unit_distance.square(), 2 - 2 * cosine)
print(f"Unit-sphere identity verified: {identity_ok}")
print("Positive rescaling preserves cosine: True")


def checked_normalize(z):
    if not torch.isfinite(z).all() or (torch.linalg.vector_norm(z, dim=1) < 1e-12).any():
        raise ValueError("Embedding must be finite and nonzero")
    return F.normalize(z, dim=1)


try:
    checked_normalize(torch.zeros(1, 2))
except ValueError:
    print("Zero-vector input: rejected")
# endregion checks

# %% [markdown]
# ## 2. 标准化的统计量来自训练集
# 改变测试样本不应改变已经拟合好的均值和标准差。

# %%
# region standardize
training = torch.tensor([[1., 10.], [2., 20.], [3., 30.]], dtype=torch.float64)
held_out = torch.tensor([[100., 1000.]], dtype=torch.float64)
mean = training.mean(0)
std = training.std(0, unbiased=False).clamp_min(1e-8)
transformed_test = (held_out - mean) / std
assert mean.tolist() == [2., 20.]
print("Standardizer fitted on: training only")
# endregion standardize
results = {"query": query.tolist(), "items": items.tolist(), "names": names,
           "dot": dot[0].tolist(), "distance": distance[0].tolist(),
           "cosine": cosine[0].tolist(), "unit_distance": unit_distance[0].tolist(),
           "standardizer_mean": mean.tolist(), "standardizer_std": std.tolist()}

# %%
figure = go.Figure()
for name, p in zip(["query", *names], [query[0].tolist(), *items.tolist()]):
    figure.add_trace(go.Scatter(x=[0, p[0]], y=[0, p[1]], mode="lines+markers", name=name))
figure.update_layout(title="The same vectors, different rankings", template="plotly_white",
                     xaxis_title="coordinate 1", yaxis_title="coordinate 2")
if "ipykernel" in sys.modules:
    figure.show(renderer="plotly_mimetype")
if directory := os.environ.get("REPRESENTATION_OUTPUT_DIR"):
    Path(directory).mkdir(parents=True, exist_ok=True)
    (Path(directory) / "geometry-and-similarity.json").write_text(json.dumps(results, indent=2) + "\n")

# %% [markdown]
# ## 检查理解
# 如果向量长度代表成交量，单位化后丢失什么？
# 参考答案：丢失总量信息；可以把方向与长度作为两个通道评估，而非默认忽略长度。
