# %% 给固定大小的批次算满载上限
# 导读：合成服务时间为每批固定八毫秒，再为每条请求增加两毫秒。只做容量演算。
from math import ceil, isclose
from statistics import mean

# region capacity
def service(b):
    return 8 + 2*b


for b in (1, 2, 4, 8):
    print(f"批量 {b}，服务 {service(b)} ms，满载 {1000*b/service(b):.1f} 请求/秒")
# endregion capacity

# %% 重放同一条到达记录
# 导读：四十条请求每隔六毫秒到达。单个工作进程按顺序等齐一批再运行，整批同时完成。
# region replay
arrivals = list(range(0, 240, 6))


def replay(b):
    free = 0
    log = []
    for i in range(0, len(arrivals), b):
        group = arrivals[i:i+b]
        start = max(free, group[-1])
        free = start + service(len(group))
        log.extend((t, start, free) for t in group)
    return log


for t, start, end in replay(4)[:4]:
    print(f"到达 {t:2}，开工 {start}，完成 {end}，延迟 {end-t} ms")
# endregion replay

# %% 延迟分位数和达标比例
# 导读：采用最近秩分位数，选排序后第 ceil(0.95n) 个值。末批在记录结束时排空。
# region tail
def metrics(b):
    log = replay(b)
    latency = sorted(end-t for t, _, end in log)
    n = len(log)
    return mean(latency), latency[ceil(0.95*n)-1], sum(x <= 40 for x in latency)/n


rows = [(b, *metrics(b)) for b in range(1, 11)]
for b, avg, tail, good in rows:
    print(f"批量 {b:2}，均值 {avg:5.1f}，P95 {tail:3} ms，达标 {good:.1%}")
# endregion tail

# %% 计算系统内的平均人数
# 导读：从首条到达算到最后完成，按毫秒数在途请求，再用总逗留时间复核面积。
# region little
log = replay(4)
duration = log[-1][2] - log[0][0]
area = sum(sum(t <= clock < end for t, _, end in log) for clock in range(duration))
rate = len(log)/duration
wait = mean(end-t for t, _, end in log)
print(f"历时 {duration} ms，完成速率 {1000*rate:.2f} 请求/秒")
print(f"平均在途 {area/duration:.3f}，速率乘平均延迟 {rate*wait:.3f}")
assert isclose(area/duration, rate*wait)
# endregion little

# %% 按服务目标筛选，再比较成本
# 导读：每毫秒忙时一单位，空闲免费。只在至少九成五请求达标的方案中比较。
# region budget
def cost(b):
    return sum(service(len(arrivals[i:i+b])) for i in range(0, len(arrivals), b))


eligible = [b for b, _, _, good in rows if good >= 0.95]
choice = min(eligible, key=cost)
print("合格批量", eligible)
print(f"最低忙时成本批量 {choice}，每请求 {cost(choice)/len(arrivals):.2f} 单位")
# endregion budget
frames = []
for b, avg, tail, good in rows:
    frames.append(dict(cells=[["批量", str(b)], ["平均延迟", f"{avg:.1f} ms"],
                              ["P95", f"{tail} ms"], ["达标比例", f"{good:.1%}"]],
                       caption=f"每批最多 {b} 条，处理整段请求共需 {cost(b)} 个忙时单位。"))
