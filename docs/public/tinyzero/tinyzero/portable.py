"""网页使用的标准库前向计算，只接受固定结构的 JSON 数值。"""

import json
import math


# region validate
def read_model(text):
    data = json.loads(text)
    if data.get("format") != "tinyzero-1":
        raise ValueError("请选择第 12 章导出的模型")
    params = data["weights"]
    for name, rows, cols in (("shared", 32, 162), ("policy", 81, 32), ("value", 1, 32)):
        weights, bias = params[name + ".weight"], params[name + ".bias"]
        if not isinstance(weights, list) or len(weights) != rows:
            raise ValueError("权重行数错误")
        for row, size in [(bias, rows)] + [(w, cols) for w in weights]:
            if not isinstance(row, list) or len(row) != size:
                raise ValueError("权重维度错误")
            if any(type(x) not in (int, float) or not -1000 <= x <= 1000 for x in row):
                raise ValueError("参数超出范围")
    return params
# endregion validate


# region portable
def portable_predict(params, board):
    def linear(name, inputs):
        weights = params[name + ".weight"]
        bias = params[name + ".bias"]
        return [b + sum(w * x for w, x in zip(row, inputs))
                for row, b in zip(weights, bias)]

    legal = board.legal_moves()
    if not legal:
        raise ValueError("终局无需网络预测")
    x = [0] * 162
    for i, move in enumerate(board.moves):
        side = 1 if i % 2 == 0 else -1
        x[move + 81 * int(side != board.turn)] = 1
    h = [max(0, y) for y in linear("shared", x)]
    logits = linear("policy", h)
    peak = max(logits[m] for m in legal)
    p = [0.0] * 81
    for m in legal:
        p[m] = math.exp(logits[m] - peak)
    total = sum(p)
    return [v / total for v in p], math.tanh(linear("value", h)[0])
# endregion portable
