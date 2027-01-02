# 用最近 slow 个收盘价计算总体标准差。fast / 3 为下轨宽度。
def indicator(close, fast, slow):
    if len(close) < slow:
        return None
    window = close[-slow:]
    avg = sum(window) / slow
    variance = sumsq(window) / slow - avg * avg
    return (close[-1] - avg) / sqrt(variance) if variance > 0.00000001 else 0

def signal(close, fast, slow, value):
    if value is None:
        return 0
    if value < -fast / 3:
        return 1
    return -1 if value >= 0 else 0
