# %% 准备输入与记录表
from itertools import product


def relu(z):
    return max(0, z)
chart = "两道折线怎样拼出异或"
columns = ['输入', '第一单元', '第二单元', '输出']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 两道折线怎样拼出异或
# region model
outputs = []
for a,b in product((0,1), repeat=2):
    s = a + b
    h1, h2 = relu(s), relu(s-1)
    out = h1 - 2*h2
    outputs.append(out)
    record([f"({a}, {b})", h1, h2, out],
           f"输入和为 {s}，第二单元从第一单元的输出中扣掉 {2*h2}。")
# endregion model

# %% 用独立条件复核
assert outputs == [a ^ b for a,b in product((0,1), repeat=2)]
def loss(w):
    return 0.5*(relu(w)-1)**2
eps = 1e-5
gradient = (loss(2+eps)-loss(2-eps))/(2*eps)
assert abs(gradient-1) < 1e-9
print(f"差分梯度 {gradient:.6f}")
