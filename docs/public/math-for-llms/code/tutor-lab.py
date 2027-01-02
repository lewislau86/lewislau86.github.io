"""数学导师的可复算微实验，Python 3.10+ 标准库即可运行。

运行本文件会逐项核对并显示 12 组实验。加 --json 可输出完整计算材料。
网页读取的情景、计算步骤和答案均从 build_labs() 生成。
这些是给定条件下的精确枚举或浮点计算，未训练模型、未估计泛化成绩。
"""

import argparse
import itertools
import json
import math
import struct

CONCEPTS = {
    "dot-product": ["mf-vectors"],
    "matrix-rank": ["mf-vectors", "mf-svd"],
    "svd": ["mf-svd"],
    "backpropagation": ["mf-backprop", "mf-derivatives"],
    "bayesian-inference": ["mf-probability"],
    "expectation-and-moments": ["mf-probability"],
    "gradient-descent": ["mf-descent"],
    "cross-entropy": ["mf-entropy", "mf-losses"],
    "attention-temperature": ["mf-attention"],
    "causal-mask": ["mf-attention"],
    "normalization-techniques": ["mf-networks"],
    "floating-point-arithmetic": ["mf-numbers", "mf-numerics"],
}


def fmt(value):
    """Keep display concise while retaining full numeric answers separately."""
    return f"{value:.8g}"


def row(label, value):
    return {"label": label, "value": value}


def case(index, label, inputs, steps, answer, prediction, explanation, assumption):
    return {
        "id": str(index),
        "label": label,
        "input": inputs,
        "steps": steps,
        "result": fmt(answer),
        "prediction": prediction,
        "answer": answer,
        "tolerance": 0.000001,
        "explanation": explanation,
        "assumption": assumption,
    }


def lab(identifier, title, parameter, chapter, anchor, cases):
    return {
        "id": identifier,
        "title": title,
        "parameter": parameter,
        "conceptIds": CONCEPTS[identifier],
        "notebook": f"/math-for-llms/notebooks/{chapter}.html",
        "lessons": [{"title": title, "url": f"/math-for-llms/{chapter}.html#{anchor}"}],
        "cases": cases,
    }


def build_labs():
    labs = []
    cases = []
    for i, t in enumerate((-2, 0, 2)):
        q, k = [2, -1], [1, t]
        products = [x * y for x, y in zip(q, k)]
        answer = sum(products)
        cases.append(case(i, f"t = {t}", f"q = [2, −1]，k = [1, {t}]。",
                          [row("对应分量相乘", f"[2 × 1, (−1) × ({t})] = {products}"),
                           row("把乘积相加", f"{products[0]} + ({products[1]}) = {answer}")],
                          answer, "q 与 k 的点积是多少？",
                          "点积逐项相乘后求和。t 增加 1，结果减少 1。",
                          "实数列向量，两个向量均有两个分量，结果是一个标量。"))
    labs.append(lab("dot-product", "逐项计算点积", "键的第二个分量 t", "vectors", "projection", cases))

    cases = []
    for i, t in enumerate((1, 2, 3)):
        det = t - 1
        answer = 1 if det == 0 else 2
        cases.append(case(i, f"t = {t}", f"A = [[1, 1], [1, {t}]]。",
                          [row("检查两列", f"第一列为 [1, 1]，第二列为 [1, {t}]"),
                           row("计算行列式", f"det(A) = 1 × {t} − 1 × 1 = {det}"),
                           row("确定独立列数", "两列相同，保留一个方向。" if answer == 1 else "行列式非零，两列独立。")],
                          answer, "A 的秩是多少？",
                          "这里两个整数列在 t = 1 时完全相同，其余两种条件下可逆。",
                          "按精确实数定义求秩。本例整数小，不涉及数值秩的容差选择。"))
    labs.append(lab("matrix-rank", "一列变化怎样改变秩", "右下角元素 t", "matrix-rank", "factor", cases))

    cases = []
    for i, s in enumerate((0.5, 1, 2)):
        answer = math.sqrt(s * s)
        energy = 9 / (9 + s * s)
        cases.append(case(i, f"s = {s}", f"A = diag(3, {s})，只保留最大奇异值及其方向。",
                          [row("奇异值", f"3 和 {s}，最大值为 3"),
                           row("秩一重建", "A₁ = diag(3, 0)"),
                           row("残差矩阵", f"A − A₁ = diag(0, {s})"),
                           row("Frobenius 范数", f"√(0² + {s}²) = {fmt(answer)}"),
                           row("保留平方能量比例", f"9 / (9 + {s}²) = {fmt(energy)}")],
                          answer, "秩一重建的 Frobenius 误差是多少？",
                          "被舍弃的奇异值是 s，残差的 Frobenius 范数等于 s。高能量保留比例仍可能丢掉整个方向。",
                          "对角矩阵的两个对角元均为正，s 小于 3；平方能量按奇异值平方之和计算。"))
    labs.append(lab("svd", "低秩近似丢掉多少", "第二个奇异值 s", "svd", "truncate", cases))

    cases = []
    for i, w in enumerate((-1, 0, 2)):
        u = 2 * w + 1
        outer, inner = 2 * u, 2
        answer = outer * inner
        cases.append(case(i, f"w = {w}", f"u = 2w + 1，L = u²，在 w = {w} 求导。",
                          [row("前向中间值", f"u = 2 × ({w}) + 1 = {u}"),
                           row("外层局部导数", f"dL/du = 2u = {outer}"),
                           row("内层局部导数", "du/dw = 2"),
                           row("沿路径相乘", f"dL/dw = {outer} × {inner} = {answer}")],
                          answer, "dL/dw 的数值是多少？",
                          "链式法则将外层对中间值的导数与中间值对权重的导数相乘。",
                          "一个标量、一条计算路径，无其他共享参数分支。"))
    labs.append(lab("backpropagation", "沿一条路径反向求导", "权重 w", "backpropagation", "chain", cases))

    cases = []
    for i, p in enumerate((0.1, 0.2, 0.5)):
        joint = 0.8 * p
        other = 0.2 * (1 - p)
        total = joint + other
        answer = joint / total
        cases.append(case(i, f"P(A) = {p}", f"P(A) = {p}，P(B|A) = 0.8，P(B|非 A) = 0.2。观测到了 B。",
                          [row("A 与 B 同时发生", f"P(A∩B) = 0.8 × {p} = {fmt(joint)}"),
                           row("非 A 与 B 同时发生", f"0.2 × (1 − {p}) = {fmt(other)}"),
                           row("全概率分母", f"P(B) = {fmt(joint)} + {fmt(other)} = {fmt(total)}"),
                           row("后验概率", f"P(A|B) = {fmt(joint)} / {fmt(total)} = {fmt(answer)}")],
                          answer, "P(A|B) 是多少？请填写 0 到 1 之间的小数。",
                          "似然相同而先验改变，后验也会改变。分母须包含 A 与非 A 两种来源。",
                          "A 与非 A 构成划分，P(B) 非零，已给出全部所需条件概率。"))
    labs.append(lab("bayesian-inference", "先验怎样改变后验", "先验概率 P(A)", "bayesian-inference", "posterior", cases))

    cases = []
    for i, n in enumerate((2, 4, 8)):
        outcomes = [sum(values) for values in itertools.product((-1, 1), repeat=n)]
        average = sum(outcomes) / len(outcomes)
        answer = sum((x - average) ** 2 for x in outcomes) / len(outcomes)
        cases.append(case(i, f"n = {n}", f"X₁ 到 X{n} 相互独立，每项等概率取 −1 或 1，S 为它们的和。",
                          [row("枚举等概率结果", f"共 2^{n} = {len(outcomes)} 个联合结果"),
                           row("S 的枚举均值", fmt(average)),
                           row("S 的总体方差", f"对所有结果平均 (S − 均值)² = {fmt(answer)}"),
                           row("S 的标准差", f"√{n} = {fmt(math.sqrt(answer))}")],
                          answer, "S 的方差是多少？",
                          "每项方差为 1，相互独立使协方差为零，所以和的方差为 n。这里枚举了全部结果。",
                          "独立且等概率，不是从少量随机样本估计方差；分母为联合结果总数。"))
    labs.append(lab("expectation-and-moments", "独立求和后的波动", "独立项数 n", "expectation-and-moments", "variance", cases))

    cases = []
    for i, rate in enumerate((0.25, 1, 2.5)):
        before, gradient = 2, 2
        after = before - rate * gradient
        answer = after * after / 2
        cases.append(case(i, f"η = {rate}", f"L(w) = w²/2，起点 w₀ = 2，学习率 η = {rate}。只更新一步。",
                          [row("起点损失", "L(2) = 2"),
                           row("起点梯度", "dL/dw = w，所以梯度为 2"),
                           row("更新后权重", f"w₁ = 2 − {rate} × 2 = {fmt(after)}"),
                           row("更新后损失", f"L(w₁) = ({fmt(after)})² / 2 = {fmt(answer)}")],
                          answer, "一步更新后的损失 L(w₁) 是多少？",
                          "这个二次函数上 w 每步乘以 1 − η。步长过大可使离最优点的距离和损失同时增加。",
                          "固定一维二次函数、精确梯度、不加动量，也不对神经网络训练作保证。"))
    labs.append(lab("gradient-descent", "步长会让损失下降吗", "学习率 η", "gradient-descent", "stability", cases))

    cases = []
    for i, p in enumerate((0.25, 0.5, 0.75)):
        answer = -math.log(p)
        cases.append(case(i, f"p = {p}", f"真实标签是甲，模型给甲的概率 p = {p}，乙的概率为 1 − p。",
                          [row("真实标签的权重", "甲为 1，乙为 0"),
                           row("交叉熵", f"−1 × ln({p}) − 0 × ln({1 - p})"),
                           row("该词元损失", f"−ln({p}) = {fmt(answer)} 奈特")],
                          answer, "这个词元的交叉熵是多少奈特？使用自然对数。",
                          "硬标签交叉熵只取真实标签处的负对数概率。分给真实标签的概率越低，损失越大。",
                          "两个类别、单个词元、硬标签、自然对数，不做 batch 或长度平均。"))
    labs.append(lab("cross-entropy", "一个词元的负对数概率", "真实标签概率 p", "cross-entropy", "risk", cases))

    cases = []
    for i, temp in enumerate((0.5, 1, 2)):
        scaled = [0, 1 / temp]
        maximum = max(scaled)
        exps = [math.exp(x - maximum) for x in scaled]
        weights = [x / sum(exps) for x in exps]
        answer = weights[1]
        entropy = -sum(p * math.log(p) for p in weights)
        cases.append(case(i, f"T = {temp}", f"两项打分为 [0, 1]，先除以正温度 T = {temp}，再作 softmax。",
                          [row("温度缩放", f"[0, {fmt(scaled[1])}]"),
                           row("减去共同最大值后取指数", f"[{fmt(exps[0])}, {fmt(exps[1])}]"),
                           row("归一化权重", f"[{fmt(weights[0])}, {fmt(weights[1])}]"),
                           row("分布熵", f"{fmt(entropy)} 奈特")],
                          answer, "第二项的 softmax 权重是多少？",
                          "调高正温度会缩小分差，使本例两个概率更接近。共同减最大值保持概率不变。",
                          "两个有限实数打分、温度严格大于零，无掩码。"))
    labs.append(lab("attention-temperature", "温度怎样改变注意力", "正温度 T", "attention", "_4-调整温度-观察熵", cases))

    cases = []
    for i, future in enumerate((-20, 0, 100)):
        p0 = math.exp(-1) / (math.exp(-1) + 1)
        p1 = 1 / (math.exp(-1) + 1)
        answer = 2 * p0 + 4 * p1
        cases.append(case(i, f"v₂ = {future}", f"位置从 0 起计。查询位置为 1，三个键的原始分数为 [0, 1, 2]，值为 [2, 4, {future}]。使用因果掩码。",
                          [row("判断可见位置", "查询 1 只能读键 0 和键 1"),
                           row("softmax 前屏蔽未来", "掩码后的分数为 [0, 1, −∞]"),
                           row("归一化权重", f"[{fmt(p0)}, {fmt(p1)}, 0]"),
                           row("加权求和", f"2 × {fmt(p0)} + 4 × {fmt(p1)} + ({future}) × 0 = {fmt(answer)}")],
                          answer, "查询位置 1 的注意力输出是多少？",
                          "未来键的权重严格为零，因此只改未来的值不会改变当前位置输出。先掩码再归一化。",
                          "单头、单行、所有打分已给定，至少一个键可见；没有再除维度缩放。"))
    labs.append(lab("causal-mask", "屏蔽未来后再聚合", "未来位置的值 v₂", "attention", "_3-遮住未来-再做-softmax", cases))

    cases = []
    for i, epsilon in enumerate((0, 0.00001, 1)):
        values = [1, 3]
        average = sum(values) / len(values)
        var = sum((x - average) ** 2 for x in values) / len(values)
        denominator = math.sqrt(var + epsilon)
        output = [(x - average) / denominator for x in values]
        answer = output[0]
        cases.append(case(i, f"ε = {epsilon}", f"对同一个 token 的 x = [1, 3] 作 LayerNorm，ε = {epsilon}，γ = 1，β = 0。",
                          [row("特征均值", fmt(average)),
                           row("总体方差", f"[({1 - average})² + ({3 - average})²] / 2 = {fmt(var)}"),
                           row("归一化分母", f"√({fmt(var)} + {epsilon}) = {fmt(denominator)}"),
                           row("输出", f"[{fmt(output[0])}, {fmt(output[1])}]")],
                          answer, "归一化后第一个分量是多少？",
                          "ε 加在方差上再开平方。ε 增大时，本例输出的绝对值变小。",
                          "沿两个特征计算总体方差，未用样本方差；本例方差为正，ε = 0 也有定义。"))
    labs.append(lab("normalization-techniques", "归一化的分母从哪来", "稳定项 ε", "normalization-techniques", "epsilon", cases))

    cases = []
    for i, increment in enumerate((0.0001, 0.0005, 0.001)):
        current = 1.0
        first = None
        for _ in range(100):
            current = struct.unpack("e", struct.pack("e", current + increment))[0]
            if first is None:
                first = current
        answer = current
        ideal = 1 + 100 * increment
        cases.append(case(i, f"Δ = {increment}", f"从 1 开始重复加 Δ = {increment} 共 100 次。每次加法后立即四舍六入五成双地存为 IEEE 754 binary16，再读回。",
                          [row("1 附近的 binary16 间隔", "2⁻¹⁰ = 0.0009765625"),
                           row("第一次写回后", fmt(first)),
                           row("100 次理想实数累加", fmt(ideal)),
                           row("100 次逐次写回后", fmt(answer)),
                           row("与理想和的差", fmt(answer - ideal))],
                          answer, "第 100 次写回后，保存的数是多少？",
                          "写回会改变下一次加法的起点。小于半个相邻刻度的更新可能每次都被舍掉。",
                          "只把每步结果转为 binary16；加数仍按 Python 二进制浮点参与加法。本例数值远离溢出区间。"))
    labs.append(lab("floating-point-arithmetic", "逐步写回会吞掉更新吗", "每次加数 Δ", "floating-point-arithmetic", "carry", cases))
    return labs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="打印可供网页重用的全部计算材料")
    parser.add_argument("--lab", help="只输出指定实验")
    args = parser.parse_args()
    labs = build_labs()
    if args.lab:
        labs = [item for item in labs if item["id"] == args.lab]
        if not labs:
            parser.error("未知实验")
    if args.json:
        print(json.dumps(labs, ensure_ascii=False, allow_nan=False, indent=2))
    else:
        for item in labs:
            print(item["title"])
            for scenario in item["cases"]:
                print(f"  {scenario['label']} → {scenario['result']}")
        print(f"已计算 {len(labs)} 组、{sum(len(x['cases']) for x in labs)} 个情景。")


if __name__ == "__main__":
    main()
