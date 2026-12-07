# 第 2 章：GPT-2——从语言建模到零样本任务（标准库小计算）
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/gpt2
#
# 只用 Python 标准库，`python gpt2.py` 一秒内跑完，输出固定。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。
# 这里不加载模型：两段代码只把论文里的两处数字重新算一遍。
# 真跑 GPT-2 的实验在同目录的 gpt2-zero-shot.py。

import math

# region params
# 论文表 2 给出四档模型的层数和宽度，§2.3 给出词表 50,257、上下文 1,024。
# 按 GPT-2 的结构逐项数参数（权重 + 偏置）：
#   词嵌入 V·d、位置嵌入 ctx·d
#   每层：注意力 QKV 与输出投影 4d²+4d，前馈层 d→4d→d 共 8d²+5d，两个 LayerNorm 4d
#   末尾再加一个 LayerNorm 2d；输出层与词嵌入共享权重，不另计
VOCAB, CTX = 50_257, 1_024


def count_params(layers, d, vocab=VOCAB, ctx=CTX):
    per_layer = (4 * d * d + 4 * d) + (8 * d * d + 5 * d) + 4 * d
    return vocab * d + ctx * d + layers * per_layer + 2 * d


# （论文里的名字，层数，宽度，论文写的参数量，OpenAI 后来更正的参数量），单位：百万
sizes = [("117M", 12, 768, 117, 124), ("345M", 24, 1024, 345, 355),
         ("762M", 36, 1280, 762, 774), ("1542M", 48, 1600, 1542, 1558)]
for name, layers, d, paper, corrected in sizes:
    total = count_params(layers, d)
    embed = (VOCAB + CTX) * d
    print(f"{name:>5}：按表 2 算得 {total / 1e6:7.2f}M（论文写 {paper}M，更正为 {corrected}M）"
          f"  其中嵌入 {embed / 1e6:5.1f}M，占 {embed / total:5.1%}")

# 论文写的数字比实际少了约 9,800×d。把词表换成 GPT-1 的 40,478，其余不变，再算一遍：
GPT1_VOCAB = 40_478
for name, layers, d, paper, _ in sizes:
    alt = count_params(layers, d, vocab=GPT1_VOCAB)
    print(f"{name:>5}：词表按 40,478 算得 {alt / 1e6:7.2f}M，四舍五入 {round(alt / 1e6)}M，论文写 {paper}M")
# endregion params

# region bloom
# 论文 §4 用 Bloom 过滤器记录 WebText 训练集的全部 8-gram，误报率上限 1/10⁸。
# 标准结论：要装下 n 个元素、误报率为 p，最省的做法每个元素需要 -ln p / (ln 2)² 位，
# 哈希函数个数取 (位数/元素)·ln 2。
p = 1e-8
bits_per_item = -math.log(p) / math.log(2) ** 2
hashes = bits_per_item * math.log(2)
print(f"误报率 {p:.0e}：每个 8-gram 约 {bits_per_item:.1f} 位，约 {hashes:.0f} 个哈希函数")

# WebText 约 40 GB 文本。8-gram 的个数约等于词数；英文网页平均每个词（含后面的空格）
# 约 6 个字节——这是本站的量级假设，论文没有给出词数。
for bytes_per_word in (5, 6, 7):
    words = 40e9 / bytes_per_word
    size_gb = words * bits_per_item / 8 / 1e9
    print(f"假设每词 {bytes_per_word} 字节：约 {words / 1e8:.0f} 亿个 8-gram（未去重），过滤器约 {size_gb:.0f} GB")

# 对照：论文用 100 万个随机字符串检验误报，一个都没命中。
# 若误报率真是 1e-8，100 万次检验的期望命中数只有：
print(f"100 万次检验的期望误报数：{1e6 * p:.2f}")
# endregion bloom
