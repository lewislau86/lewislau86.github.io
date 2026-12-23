# %% 准备输入与记录表
jobs = [("A",0,80),("B",10,20),("C",20,20),("D",130,10)]
chart = "同一批请求在单个服务台依次执行"
columns = ['请求', '到达毫秒', '等待毫秒', '完成毫秒']
frames = []


def record(values, caption):
    cells = [[key, str(value)] for key, value in zip(columns, values)]
    frames.append(dict(cells=cells, caption=caption))
    print("  ".join(value for _, value in cells))


# %% 同一批请求在单个服务台依次执行
# region model
free = 0
latencies = []
for name,arrival,duration in jobs:
    start = max(arrival,free)
    free = start+duration
    latencies.append(free-arrival)
    record([name,arrival,start-arrival,free],
           f"{name} 在 {start} ms 开始，服务 {duration} ms，端到端用时 {free-arrival} ms。")
# endregion model

# %% 用独立条件复核
assert latencies == [80,90,100,10]
area = sum(sum(t < finish and arrival <= t
               for (_,arrival,_),finish in zip(jobs,[80,100,120,140]))
           for t in range(free))
assert area == sum(latencies)
print(f"平均延迟 {sum(latencies)/len(jobs):.1f} ms，平均在途 {area/free:.1f}")
