"""单头自注意力实作。只用标准库，运行 python3 attention.py 验证。"""
# region solution
import math


def attention(q, k, v, causal=True):
    """输入 Q、K 为 n×d，V 为 n×dv，输出 n×dv。"""
    output = []
    for i, query in enumerate(q):
        limit = i + 1 if causal else len(k)
        scores = [
            sum(a * b for a, b in zip(query, key)) / math.sqrt(len(query))
            for key in k[:limit]
        ]
        peak = max(scores)
        weights = [math.exp(s - peak) for s in scores]
        z = sum(weights)
        output.append([
            sum(w * value for w, value in zip(weights, column)) / z
            for column in zip(*v[:limit])
        ])
    return output
# endregion solution


# region checks
def check(fn):
    from math import exp, isclose, isfinite, sqrt

    p = 1 / (1 + exp(-1 / sqrt(2)))
    basis = [[1., 0.], [0., 1.]]
    cases = [
        ("单个 token 与输出宽度", [[2]], [[-1]], [[1, 2, 3]], True, [[1, 2, 3]]),
        ("等分时取均值", [[0], [0]], [[1], [2]], [[2], [6]], False, [[4], [4]]),
        ("点积、缩放和逐行归一化", basis, basis, [[0], [1]], False, [[1-p], [p]]),
        ("因果掩码与未来信息", basis, basis, [[0], [1]], True, [[0], [p]]),
        ("数值稳定性", [[1000], [1000]], [[1000], [999]], basis, True, [[1, 0], [1, 0]]),
        ("三行非对称输入", [[1], [0], [-1]], [[0], [1], [1]], [[1], [0], [0]],
         True, [[1], [0.5], [1/(1 + 2*exp(-1))]]),
    ]
    for label, q, k, v, causal, expected in cases:
        output = fn(q, k, v, causal)
        if not isinstance(output, list) or len(output) != len(expected):
            raise AssertionError(f"{label} · 请返回包含 {len(q)} 行的列表")
        for i, (row, target) in enumerate(zip(output, expected)):
            if not isinstance(row, list) or len(row) != len(target):
                raise AssertionError(f"{label} · 第 {i+1} 行应有 {len(target)} 个分量")
            if not all(isfinite(x) and isclose(x, y, rel_tol=1e-6, abs_tol=1e-7)
                       for x, y in zip(row, target)):
                raise AssertionError(f"{label} · 第 {i+1} 行得到 {row}，预期 {target}")
        print(f"✓ {label}")
    print("全部通过 · 单头注意力")


if __name__ == "__main__":
    check(attention)
# endregion checks
