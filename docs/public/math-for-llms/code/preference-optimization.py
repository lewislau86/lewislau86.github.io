# %% 准备输入与记录表
from math import log, exp, log1p, isclose
reference_odds = 2
beta = 0.5
chart = "固定偏好对，改变策略的相对几率"
columns = ['策略几率', '相对倍数', '偏好概率', 'DPO损失']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 固定偏好对，改变策略的相对几率
# region model
def softplus(x):
    return max(x,0) + log1p(exp(-abs(x)))


for odds in (0.5,1,2,4,8):
    ratio = odds/reference_odds
    margin = beta*log(ratio)
    loss = softplus(-margin)
    preference = exp(-loss)
    record([odds,ratio,f"{preference:.3f}",f"{loss:.3f}"],
           f"相对参考策略，胜答与负答的概率比变成原来的 {ratio:g} 倍。")
    assert isclose(softplus(-margin)-softplus(margin), -margin, abs_tol=1e-12)
# endregion model

# %% 用独立条件复核
assert softplus(0) == log(2)
assert isclose(preference,2/3)
print(f"标签对调后的末轮损失 {softplus(margin):.3f}")
