# %% 准备输入与记录表
d_in, d_out = 512, 768
dense = d_in * d_out
chart = "固定输入，逐步增加适配器秩"
columns = ["秩", "可训练参数", "稠密参数", "占比"]
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 固定输入，逐步增加适配器秩
# region model
for rank in (1, 4, 8, 16, 32):
    trainable = rank * (d_in + d_out)
    record(
        [rank, trainable, dense, f"{trainable/dense:.2%}"],
        f"先把 {d_in} 维压到 {rank} 维，再映射到 {d_out} 维。",
    )
# endregion model


# %% 用独立条件复核
def mv(matrix, vector):
    return [sum(a * b for a, b in zip(row, vector)) for row in matrix]


x, a, b = [2, 1], [[1, -1]], [[3], [2]]
delta = [[row[0] * v for v in a[0]] for row in b]
assert mv(b, mv(a, x)) == mv(delta, x) == [3, 2]
print("低秩增量", mv(delta, x))

# %% 同一输入输出维数下，改变 LoRA 的秩
# 导读：柱长只比较可训练参数量，不表示真实训练速度或精度。
ranks_lens = [1, 4, 8, 16, 32]
lens = dict(
    title="改变秩，核对低秩分支形状与参数量",
    figure="fine-tuning",
    controls=[dict(label="秩", values=ranks_lens, initial=8)],
    scenarios=[],
)
for r in ranks_lens:
    n = r * (d_in + d_out)
    lens["scenarios"].append(
        dict(
            params=[r],
            frames=[
                dict(
                    lines=[
                        dict(points=[[85, 180], [500, 180]], color="grid"),
                        dict(
                            points=[
                                [85, 180],
                                [
                                    85 + 415 * n / (max(ranks_lens) * (d_in + d_out)),
                                    180,
                                ],
                            ],
                            color="teal",
                            width=24,
                        ),
                    ],
                    labels=[dict(point=[300, 100], text=f"{d_in} → {r} → {d_out}")],
                    metrics=[
                        ["A 的形状", f"{r} × {d_in}"],
                        ["B 的形状", f"{d_out} × {r}"],
                        ["可训练参数", f"{n:,}"],
                        ["占稠密矩阵", f"{n/dense:.2%}"],
                    ],
                    caption="横条以本组最大秩 32 的参数量为满格。增大秩会增加可训练参数，不直接给出质量保证。",
                )
            ],
        )
    )
