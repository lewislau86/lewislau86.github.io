# %% 准备输入与记录表
x = [1, 1, 4, 4, 2, 2]
kernel = [-1, 0, 1]
chart = "边缘检测器逐格滑动"
columns = ['起点', '左端', '右端', '响应']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 边缘检测器逐格滑动
# region model
def correlate(signal, stride=1):
    return [sum(w*v for w,v in zip(kernel, signal[i:]))
            for i in range(0, len(signal)-len(kernel)+1, stride)]


response = correlate(x)
for i,value in enumerate(response):
    record([i, x[i], x[i+2], value],
           f"窗口 {x[i:i+3]}，右端减左端得到 {value}。")
# endregion model

# %% 用独立条件复核
assert response == [x[i+2]-x[i] for i in range(len(x)-2)]
assert correlate([a+10 for a in x]) == response
assert correlate(x,2) == response[::2]
print("步幅为二", correlate(x,2))
