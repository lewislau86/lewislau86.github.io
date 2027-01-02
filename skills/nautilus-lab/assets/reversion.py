# 收盘价低于长期均线一定比例时买入，回到均线时卖出。
def indicator(close, fast, slow):
    if len(close) < slow:
        return None
    mean = sum(close[-slow:]) / slow
    return (close[-1] / mean - 1) * 100

def signal(close, fast, slow, value):
    if value is None:
        return 0
    if value < -fast / 2:
        return 1
    return -1 if value >= 0 else 0
