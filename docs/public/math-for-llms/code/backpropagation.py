# %% 同一个上下文，两次观察
# 导读：第一次接甲，第二次接乙。固定相同的输入，观察两条损失谁更大。
from math import exp, log1p, isclose


# region forward
def softplus(x):
    return max(x, 0) + log1p(exp(-abs(x)))


def objective(w, b):
    g = 2*w + b
    return (softplus(-g) + softplus(g))/2


w, b = 1.0, -1.0
g = 2*w+b
p = exp(-softplus(-g))
left, right = softplus(-g), softplus(g)
print(f"甲 {left:.6f}  乙 {right:.6f}  均值 {objective(w,b):.6f}")
# endregion forward

# %% 从均值往回走
# 导读：每个分支先乘 1/2，再把到达同一个分差的贡献加在一起。
# region backward
from_a = (p-1)/2
from_b = p/2
dg = from_a + from_b
dw, db = 2*dg, dg
print(f"甲回传 {from_a:.6f}  乙回传 {from_b:.6f}  合计 {dg:.6f}")
print(f"权重梯度 {dw:.6f}  偏置梯度 {db:.6f}")
# endregion backward
trace = [
    ("均值", "起点", 1.0, "均值对自身的导数为 1。"),
    ("拆分", "每条损失", 0.5, "两条记录各占一半，两条边都要乘 0.5。"),
    ("甲分支", "分差贡献", from_a, "甲希望增加分差，给出负的贡献。"),
    ("乙分支", "分差贡献", from_b, "乙希望减小分差，正的贡献更大。"),
    ("共享分差", "合计", dg, "相加后才知道整批的更新方向。"),
    ("到参数", "权重梯度", dw, f"输入为 2，权重梯度是偏置梯度 {db:.6f} 的两倍。"),
]
frames = [dict(cells=[["回传位置", name], ["局部结果", key], ["数值", f"{val:.6f}"],
                      ["进度", f"{i}/{len(trace)}"]], caption=note)
          for i, (name, key, val, note) in enumerate(trace, 1)]

# %% 让差分揪出一次覆盖写入
# 导读：故意只保留最后一条分支，比较它和完整梯度各离数值导数多远。
# region verify
h = 1e-5
num_w = (objective(w+h,b)-objective(w-h,b))/(2*h)
num_b = (objective(w,b+h)-objective(w,b-h))/(2*h)
print(f"差分 ({num_w:.6f}, {num_b:.6f})")
print(f"只留乙 ({2*from_b:.6f}, {from_b:.6f})")
assert isclose(dw, num_w) and isclose(db, num_b)
# endregion verify

# %% 两种目标下，同一步会怎样
# 导读：按整批梯度下降一步。先猜甲的损失能否也下降。
rate = 0.1
new_w, new_b = w-rate*dw, b-rate*db
new_g = 2*new_w+new_b
print(f"分差 {new_g:.6f}  甲 {softplus(-new_g):.6f}  均值 {objective(new_w,new_b):.6f}")
assert objective(new_w, new_b) < objective(w, b) and softplus(-new_g) > left

# %% 重复相乘的尺度
# 导读：让标量链每层都有同一个局部导数，观察深度翻倍的影响。
for depth in (5, 10, 20):
    print(f"{depth} 层  乘 0.8 得 {0.8**depth:.6f}  乘 1.2 得 {1.2**depth:.6f}")
