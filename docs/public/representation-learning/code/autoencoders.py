# %% [markdown]
# # 自编码器与重构表征
# 三维输入中，高方差干扰和低方差信号竞争瓶颈容量。
# 运行：python autoencoders.py
# 正文：https://lewislau86.github.io/representation-learning/autoencoders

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
    latent = torch.randn(n, 3, generator=generator)
    x = latent * torch.tensor([4., 0.5, 0.1])
    y = (latent[:, 1] > 0).double()
    return x, y


x_train, y_train = make_data(1024, 300)
x_val, y_val = make_data(512, 301)
x_test, y_test = make_data(1024, 302)
# 只中心化，不做逐维标准化：保留输入尺度对重构目标的影响
center = x_train.mean(0)
x_train, x_val, x_test = (x - center for x in (x_train, x_val, x_test))
batch_plan = torch.randint(1024, (800, 128),
                           generator=torch.Generator().manual_seed(400))
# endregion data

# %%
# region model
class Autoencoder(nn.Module):
    def __init__(self, latent_dim):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(3, 16), nn.ReLU(), nn.Linear(16, latent_dim))
        self.decoder = nn.Sequential(nn.Linear(latent_dim, 16), nn.ReLU(), nn.Linear(16, 3))

    def forward(self, x):
        return self.decoder(self.encoder(x))
# endregion model

# %%
# region train
def train(latent_dim, seed):
    torch.manual_seed(seed)
    model = Autoencoder(latent_dim)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    history = []
    for step, indices in enumerate(batch_plan, 1):
        reconstruction = model(x_train[indices])
        loss = nn.functional.mse_loss(reconstruction, x_train[indices])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if step % 100 == 0:
            with torch.no_grad():
                history.append({"step": step,
                                "train_mse": nn.functional.mse_loss(model(x_train), x_train).item(),
                                "validation_mse": nn.functional.mse_loss(model(x_val), x_val).item()})
    model.eval()
    return model, history
# endregion train

# %% [markdown]
# ## 1. 先完成无标签训练，再冻结编码器拟合线性探针
# 训练使用原始尺度的逐元素 MSE。标签只用于训练后的探针。
# k=1 和 k=2 用相同宽度、步数与 batch，但参数量随瓶颈维度变化。

# %%
# region probe
def probe_accuracy(train_z, train_y, test_z, test_y):
    train_z, test_z = train_z.double(), test_z.double()
    mean, std = train_z.mean(0), train_z.std(0, unbiased=False).clamp_min(1e-8)
    a = torch.cat(((train_z - mean) / std, torch.ones(len(train_z), 1)), dim=1)
    b = torch.cat(((test_z - mean) / std, torch.ones(len(test_z), 1)), dim=1)
    penalty = torch.eye(a.shape[1], dtype=a.dtype) * 1e-3
    penalty[-1, -1] = 0
    weight = torch.linalg.solve(a.T @ a + penalty, a.T @ (2 * train_y - 1))
    return ((b @ weight > 0) == test_y.bool()).double().mean().item()
# endregion probe

# %%
rows = {}
for k in (1, 2):
    records = []
    for seed in (11, 22, 33):
        model, history = train(k, seed)
        with torch.no_grad():
            before = {name: p.detach().clone() for name, p in model.encoder.named_parameters()}
            # 推断时禁用梯度，编码器不参加探针拟合
            train_z, test_z = model.encoder(x_train), model.encoder(x_test)
            accuracy = probe_accuracy(train_z, y_train, test_z, y_test)
            per_coordinate = (model(x_test) - x_test).square().mean(0)
            row = {"seed": seed, "test_mse": per_coordinate.mean().item(),
                   "test_accuracy": accuracy, "per_coordinate_mse": per_coordinate.tolist(),
                   "parameters": sum(p.numel() for p in model.parameters()), "history": history}
            for name, p in model.encoder.named_parameters():
                torch.testing.assert_close(p, before[name], rtol=0, atol=0)
            assert torch.isfinite(per_coordinate).all()
        records.append(row)
    rows[f"ae{k}"] = records

# PCA 用同一份中心化训练集拟合，同样接受独立测试和同一种线性探针
_, _, vh = torch.linalg.svd(x_train.double(), full_matrices=False)
pca = {}
for k in (1, 2):
    train_z, test_z = x_train.double() @ vh[:k].T, x_test.double() @ vh[:k].T
    pca[f"pca{k}"] = {"test_mse": (test_z @ vh[:k] - x_test).square().mean().item(),
                       "test_accuracy": probe_accuracy(train_z, y_train, test_z, y_test)}
for kind, records in rows.items():
    mse = [r["test_mse"] for r in records]
    acc = [r["test_accuracy"] * 100 for r in records]
    print(f"{kind} test MSE: {sum(mse)/3:.6f} [{min(mse):.6f}, {max(mse):.6f}]; "
          f"probe accuracy: {sum(acc)/3:.2f}% [{min(acc):.2f}, {max(acc):.2f}]; "
          f"parameters={records[0]['parameters']}")
for kind, row in pca.items():
    print(f"{kind} test MSE: {row['test_mse']:.6f}; probe accuracy: {100*row['test_accuracy']:.2f}%")
print("Protocol: fixed data; 3 initialization seeds; 800 updates; batch=128; labels only for probes.")
print("Frozen encoder unchanged by probe fitting: verified")
results = {"rows": rows, "pca": pca,
           "protocol": {"initialization_seeds": [11, 22, 33], "data_seeds": [300, 301, 302],
                        "updates": 800, "batch_size": 128, "learning_rate": 0.01,
                        "input_scales": [4., 0.5, 0.1], "train_mean": center.tolist()}}

# %%
figure = go.Figure()
for kind, records in rows.items():
    for row in records:
        figure.add_trace(go.Scatter(x=[h["step"] for h in row["history"]],
                                   y=[h["validation_mse"] for h in row["history"]],
                                   mode="lines", name=f"{kind}, seed={row['seed']}"))
figure.update_layout(title="Validation reconstruction MSE", template="plotly_white",
                     xaxis_title="updates", yaxis_title="elementwise MSE")
if "ipykernel" in sys.modules:
    figure.show(renderer="plotly_mimetype")
if directory := os.environ.get("REPRESENTATION_OUTPUT_DIR"):
    Path(directory).mkdir(parents=True, exist_ok=True)
    (Path(directory) / "autoencoders.json").write_text(json.dumps(results, indent=2) + "\n")

# %% [markdown]
# ## 检查理解
# 若把每维输入都除以训练集标准差，重构目标会如何变化？
# 参考答案：相当于改变原始坐标的误差权重；小幅度信号不再因单位较小而被轻视。
# 练习先在训练/验证阶段声明新方案，保持测试隔离，分别报告逐维重构和探针准确率。
