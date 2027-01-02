# 价格变化率。slow 为回看间隔，fast 为涨跌幅阈值（百分数）。
def indicator(close, fast, slow):
    if len(close) <= slow:
        return None
    return (close[-1] / close[-slow-1] - 1) * 100

def signal(close, fast, slow, value):
    if value is None:
        return 0
    if value > fast:
        return 1
    return -1 if value < -fast else 0
