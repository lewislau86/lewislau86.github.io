# close 只含截至当日的收盘价，按从旧到新排列，单位为元。
def indicator(close, fast, slow):
    if len(close) < slow:
        return None
    recent = sum(close[-fast:]) / fast
    base = sum(close[-slow:]) / slow
    return 100 * (recent / base - 1)

def signal(close, fast, slow, value):
    if value is None:
        return 0
    if value > 1:
        return 1
    if value < -1:
        return -1
    return 0
