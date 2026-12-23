# %% 准备输入与记录表
hit_a, hit_b = 0.8, 0.2
chart = "观测到一次命中后更新来源概率"
columns = ['来源先验', '来源贡献', '证据概率', '来源后验']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 观测到一次命中后更新来源概率
# region model
posteriors = []
for prior in (0.1, 0.2, 0.5, 0.8):
    joint = prior * hit_a
    evidence = joint + (1-prior)*hit_b
    post = joint / evidence
    posteriors.append(post)
    record([f"{x:.3f}" for x in (prior, joint, evidence, post)],
           f"两种来源共贡献 {evidence:.3f} 的命中概率，其中 A 贡献 {joint:.3f}。")
# endregion model

# %% 用独立条件复核
assert abs(posteriors[1]-0.5) < 1e-12
assert all(abs(p/(1-p) - 4*q/(1-q)) < 1e-10
           for q,p in zip((0.1,0.2,0.5,0.8), posteriors))
