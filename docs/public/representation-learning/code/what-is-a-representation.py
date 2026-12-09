# %% [markdown]
# # 从原始数据到可用表征
# 同一批合成样本，比较原始输入、人工表征和监督学习表征。
# CPU 即可；依赖见本书 requirements.txt。先预测哪条基线能区分四个象限，再运行。
#
# 运行：python what-is-a-representation.py
# 完整正文：https://lewislau86.github.io/representation-learning/what-is-a-representation

# %%
import json
import os
from pathlib import Path
import sys

import torch
from torch import nn
import plotly.graph_objects as go

torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)

# region data
def make_data(n, seed):
    generator = torch.Generator().manual_seed(seed)
    if n % 4:
        raise ValueError("n must be divisible by four for balanced quadrants")
    magnitude = 0.05 + 0.95 * torch.rand(n // 4, 2, generator=generator)
    signs = torch.tensor([[1., 1.], [-1., 1.], [-1., -1.], [1., -1.]])
    x = (signs[:, None, :] * magnitude[None, :, :]).reshape(n, 2)
    x = x[torch.randperm(n, generator=generator)]
    y = (x[:, 0] * x[:, 1] > 0).float().unsqueeze(1)
    return x, y


x_train, y_train = make_data(1024, 100)
x_val, y_val = make_data(512, 101)
x_test, y_test = make_data(1024, 102)
batch_plan = torch.randint(1024, (400, 128),
                           generator=torch.Generator().manual_seed(200))
# endregion data

# %% [markdown]
# ## 1. 固定预测头，让三种表示接受同一任务
# 人工特征使用已知的生成规则；学习表征使用训练标签联合优化。
# 这不是自监督学习，也不是等参数量的模型能力竞赛。

# %%
# region model
class Features(nn.Module):
    def forward(self, x):
        return torch.stack((x[:, 0] * x[:, 1], x.square().sum(1)), dim=1)


class Classifier(nn.Module):
    def __init__(self, kind):
        super().__init__()
        self.head = nn.Linear(2, 1)
        if kind == "raw":
            self.encoder = nn.Identity()
        elif kind == "engineered":
            self.encoder = Features()
        else:
            self.encoder = nn.Sequential(nn.Linear(2, 16), nn.Tanh(), nn.Linear(16, 2))

    def forward(self, x):
        return self.head(self.encoder(x))
# endregion model

# %%
# region train
def train(kind, seed):
    torch.manual_seed(seed)  # 只负责模型初始化；数据和 batch 已经生成
    model = Classifier(kind)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.02)
    for indices in batch_plan:
        logits = model(x_train[indices])
        loss = nn.functional.binary_cross_entropy_with_logits(logits, y_train[indices])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    model.eval()
    with torch.no_grad():
        accuracy = lambda x, y: ((model(x) > 0) == y.bool()).float().mean().item()
        metrics = {"train": accuracy(x_train, y_train), "validation": accuracy(x_val, y_val),
                   "test": accuracy(x_test, y_test),
                   "parameters": sum(p.numel() for p in model.parameters())}
    return model, metrics
# endregion train

# %% [markdown]
# ## 2. 固定预算后报告三个初始化种子
# 不根据测试集挑模型。使用第 400 步的最终参数，分别记录训练、验证和测试准确率。

# %%
rows = {}
learned_view = None
for kind in ("raw", "engineered", "learned"):
    records = []
    for seed in (11, 22, 33):
        model, metrics = train(kind, seed)
        records.append({"seed": seed, **metrics})
        if kind == "learned" and seed == 11:
            with torch.no_grad():
                learned_view = model.encoder(x_test[:160]).tolist()
    rows[kind] = records
    values = [r["test"] * 100 for r in records]
    mean = sum(values) / len(values)
    print(f"{kind:10s} test accuracy: {mean:.2f}% [{min(values):.2f}, {max(values):.2f}]; "
          f"parameters={records[0]['parameters']}")
print("Protocol: fixed data; 3 initialization seeds; 400 updates; batch=128; final checkpoint.")
assert batch_plan.shape == (400, 128)
assert all(torch.isfinite(torch.tensor(r["test"])) for rs in rows.values() for r in rs)
results = {"rows": rows, "raw": x_test[:160].tolist(),
           "engineered": Features()(x_test[:160]).tolist(), "learned": learned_view,
           "labels": y_test[:160, 0].tolist(),
           "protocol": {"data_seeds": [100, 101, 102], "initialization_seeds": [11, 22, 33],
                        "updates": 400, "batch_size": 128, "learning_rate": 0.02}}

# %% [markdown]
# ## 3. 看一次变换后的坐标
# 交互图展示种子 11 的学习表征；表征轴可以旋转，不能把坐标轴直接命名为真实概念。

# %%
figure = go.Figure()
for label in (0, 1):
    points = [p for p, y in zip(learned_view, results["labels"]) if y == label]
    figure.add_trace(go.Scatter(x=[p[0] for p in points], y=[p[1] for p in points],
                               mode="markers", name=f"class {label}"))
figure.update_layout(title="Supervised learned representation (seed 11)",
                     xaxis_title="z1", yaxis_title="z2", template="plotly_white")
if "ipykernel" in sys.modules:
    figure.show(renderer="plotly_mimetype")
if directory := os.environ.get("REPRESENTATION_OUTPUT_DIR"):
    Path(directory).mkdir(parents=True, exist_ok=True)
    (Path(directory) / "what-is-a-representation.json").write_text(json.dumps(results, indent=2) + "\n")

# %% [markdown]
# ## 检查理解
# 把生成标签改成只取决于 x 的第一维，人工乘积特征还合适吗？
# 参考答案：当前人工变换不保留第一维的符号；原始输入反而可由线性头直接读取。
# 只对当前合成任务下结论，不能由此推断任何行情预测收益。
