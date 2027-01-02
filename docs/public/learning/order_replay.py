"""单张已接受买单的成交回放练习。仅用标准库，合成回报，不接交易系统。"""
# region solution
def replay(total, fills):
    """按到达顺序重放 (成交号, 手数, 价格分)，返回 (累计量, 剩余量, 成交额分)。"""
    seen = {}
    filled = amount = 0
    for trade_id, size, price in fills:
        if trade_id in seen:
            if seen[trade_id] != (size, price):
                raise ValueError("同号冲突，需核对原始回报")
            continue
        if filled + size > total:
            raise ValueError("超额成交")
        seen[trade_id] = (size, price)
        filled += size
        amount += size * price
    return filled, total - filled, amount
# endregion solution


# region checks
def check(function):
    a = ("A", 2, 10000)
    b = ("B", 3, 10100)
    cases = [
        ("未成交", 5, [], (0, 5, 0)),
        ("部分成交", 5, [a], (2, 3, 20000)),
        ("重连补报", 5, [a, a, b, a], (5, 0, 50300)),
        ("同量同价不同号", 6, [a, ("C", 2, 10000)], (4, 2, 40000)),
        ("同号异价", 6, [a, ("A", 2, 10500)], None),
        ("超额成交", 4, [a, b], None),
    ]
    for name, total, fills, expected in cases:
        try:
            result = function(total, fills)
        except ValueError:
            if expected is not None:
                raise AssertionError(name + " 不应报错")
        else:
            if expected is None:
                raise AssertionError(name + " 应抛出 ValueError")
            if result != expected:
                raise AssertionError(f"{name} 期望 {expected}，得到 {result}")
        print("通过", name)
    print("全部通过 · 订单回放")


if __name__ == "__main__":
    check(replay)
# endregion checks
