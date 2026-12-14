"""按原书许可导入《GGUF 量化内幕》。用法见 docs/guide/course-conventions.md。

只读上游 Markdown，不运行上游代码。附录 C 已校订的可运行代码以本站
reference.py 为准，原书其余多语言示意片段按章收在带 region 的文本文件中。
"""
import json
from pathlib import Path
import re
import subprocess
import sys
from textwrap import dedent

ROOT = Path(__file__).resolve().parents[1] / 'docs'
BOOK = 'gguf-quant-internals'
OUT = ROOT / BOOK
PUBLIC = ROOT / 'public' / BOOK
UPSTREAM = 'https://github.com/datawhalechina/gguf-quant-internals'
REV = 'fb0e2be4a37717f1683d08cc1861db821761daad'
PARTS = [
    (0, '第一部分 · 数值与容器'), (3, '第二部分 · 简单块量化'),
    (5, '第三部分 · K 系列超级块'), (10, '第四部分 · 码本与混合精度'),
    (14, '第五部分 · 工具链与验证'), (20, '附录 · 实现与速查'),
]
# 主题名、学习目标、易错点、自测、答案。附录只加查阅提示。
LESSONS = '''
why-quantize|用每权重比特数估算模型体积，解释内存带宽怎样影响解码速度。|文件体积只包括磁盘上的内容。估算运行内存还要为 KV 缓存、临时张量和运行时留出空间。|模型权重缩小一半，生成速度就一定翻倍吗？|只有读取权重是唯一瓶颈且有效带宽不变时，带宽模型才给出两倍。解包、缓存访问和调度也会花时间。
numbers-and-error|比较浮点和定点表示，分清舍入、截断和任务质量损失。|对每个权重一视同仁的均方误差，可能掩盖少数对模型输出影响很大的权重。|两个方案的平均权重误差接近，还要比较什么？|在同一批评测文本上比较困惑度、输出分布和任务成绩。若有校准数据，还可以检查误差在高频激活方向上的大小。
container|从文件头找到张量目录，按对齐要求算出张量在文件内的位置。|张量偏移量以数据段起点为基准。跳过目录后还要处理对齐填充。|读到了 GGUF 文件头，能确定每个张量都能参与推理吗？|还要逐个核对张量类型、块布局和后端支持。能解析容器只是第一步。
q4-0|拆开一个 Q4_0 块，算出实际位宽，并按正确顺序还原权重。|同一个字节里的两个码在输出中相隔 16 个位置。逐字节交替写回高低半字节会打乱权重顺序。|一个块有 32 个 4 位码，为什么要读 18 字节？|32 个码占 16 字节，整块共享的 FP16 尺度再占 2 字节。平均每个权重占 18 × 8 ÷ 32 = 4.5 位。
simple-blocks|对比 Q8_0、Q4_1、Q5_0 和 Q5_1 各自保存的尺度、偏移和高位。|比较简单块时，码位宽之外还有每块共享的参数，必须一起计入体积。|Q4_1 比 Q4_0 多出的两个字节用在哪里？|它额外保存一个 FP16 最小值，使整个重建区间可以平移。每 32 个权重因此多用 16 位。
k-quants|区分超级块和子块，追踪子块的尺度怎样由共享参数恢复。|不同 K 格式的子块长度和参数布局各有差异，读代码前先核对具体格式。|同一超级块里的子块为什么还要有自己的尺度？|各段权重的幅度可能相差很大。子块参数让局部动态范围各自适配，共享上层尺度则减少保存这些参数的开销。
q4-k|按字节拆解 Q4_K，复原八组子块参数，并跟踪一次反量化。|量化端已经把归一化系数折进超级块尺度，解码端再除一次会把结果缩小。|Q4_0 与 Q4_K 都是 4.5 bpw，额外的子块参数从哪里省出来？|256 个权重的码都占 128 字节。Q4_0 用八个 FP16 尺度，Q4_K 用两个 FP16 参数加 12 字节打包参数，两者都另占 16 字节。
q5-k|把独立的高位平面与低四位合并，解释 Q5_K 的存储开销。|读取高位时要同时确定字节位置和位掩码。只取低四位会丢掉码值的上半区。|256 个权重各多存一位，需要多大空间？|256 位正好是 32 字节，这就是 Q5_K 比 Q4_K 多出的高位平面。
q6-k|辨认 Q6_K 的低位、高位和有符号子尺度，按位置恢复六位码。|Q6_K 把全局尺度放在块尾。照搬 Q4_K 的开头两个字节会读到低位数据。|检查输出时发现前 128 个值正确，后半段异常，先查哪里？|检查后半段的低位和高位起点，以及子尺度是否前进了八个位置。用前后尺度不同的测试块很容易区分这两种问题。
low-bit-k|对照 Q2_K 和 Q3_K 的编码方式，计算更低位宽的收益与误差。|低位格式的共享参数占比更高，直接按标称位宽估算文件体积会偏小。|为什么 Q2_K 的平均位宽高于两位？|每 256 个权重的码占 64 字节，还要存 16 字节子块参数和 4 字节全局参数，共 84 字节，折合 2.625 bpw。
iq-codebooks|跟踪重要性矩阵怎样影响量化选择，读懂 IQ1_S 的索引和查表过程。|校准语料决定了重要性统计覆盖什么场景。评测时需另留样本检查泛化。|解码 IQ1_S 时只有索引和尺度，能恢复权重吗？|还需要与编码端一致的码本、位序和偏移规则。同一个索引引用的向量一旦不同，整组权重都会改变。
unsloth-dynamic|区分模型级混合策略与张量编码，学会核对 UD 模型的实际组成。|文件名描述整体策略。推理后端能否加载模型取决于文件内每一种张量类型。|收到一个陌生的 UD 模型，怎样做兼容性检查？|读取张量目录，列出不同类型和各自的字节占比，再核对目标后端是否实现了这些类型的运算。
ternary|对比稀疏三值与稠密三值的打包方法，识别模型依赖的额外变换。|不同分支可能给同一编号分配不同含义。先核对模型对应的分支、布局和变换，再尝试解码。|为什么一个字节能容纳五个三值数，却放不下六个？|五个三值数有 243 种组合，一个字节有 256 种状态。六个三值数需要 729 种状态。
mixed-precision|根据张量类型分布估算模型位宽，读懂文件名中的混合精度标记。|按张量个数平均位宽会让小张量的影响过大，应该按每个张量的权重数加权。|两个同名量化档位的模型为什么实际 bpw 不同？|架构、张量大小和保留高精度的比例都可能不同。用权重总字节数乘八再除以总权重数，才能比较实际平均位宽。
toolchain|串起格式转换、校准、量化和部署前验证，找出各阶段的输入与产物。|容器转换和低位量化是两个步骤。转换后先检查高精度基线，便于定位误差。|要比较两种量化方案，应该从哪个文件出发？|两次都从同一份高精度基线出发，固定校准与评测设置，避免前一次的误差传给下一次。
llama-cpp|从类型编号追到块结构和函数表，理解新格式需要接入哪些环节。|只有枚举值还无法执行推理。检查块大小、参考实现和目标后端的运算路径。|为什么新增格式要先写容易核对的参考实现？|参考实现给出固定输入的预期结果，之后可逐块比较 SIMD 或其他后端的输出，定位偏移与位序错误。
performance|区分预填充与逐词解码，用吞吐、首字延迟和尾延迟描述一次基准。|冷热启动、线程数和上下文长度都会改变结果。比较前记录硬件和运行条件。|模型变小了，为什么每秒生成的 token 反而更少？|节省的读带宽可能抵不过解包和查表的代价。还应确认硬件是否命中了该格式的优化内核。
validation|为一个解码器设计从已知字节、完整张量到模型质量的三层检查。|全零样本很容易掩盖错位。加入高低位不同、子块尺度不同的样本，才能检查顺序。|通过逐块比对后，为什么还要跑模型级评测？|逐块测试能检查解码规则，模型级评测还能发现张量选型、额外变换和误差累积对任务的影响。
interoperability|列出跨引擎读取前必须确认的元数据、编号、布局与变换约定。|即使两个引擎都能打开文件，也要比较同一个张量的解码值以及相同输入的输出。|转回高精度格式能找回量化前的权重吗？|多个原始值可能被映射到同一个码。解码只能给出该码的重建值，无法确定原始值是哪一个。
standardization|用布局、解码公式和验证样本评估一种新格式的可移植性。|格式名称可能跨分支复用，记录具体实现版本才能复查结论。|为新格式写一份便于独立实现的说明，应提供什么？|明确类型标识、字节顺序、块参数、解码公式和额外变换，附上覆盖边界值的输入字节与预期输出。
formulas|按格式查找块大小、有效位宽和反量化公式。
byte-layouts|对照字节图、结构体和字段偏移，检查每个块的存储顺序。
reference|下载并运行 Python 样例，逐块检查解析和解码结果。
gguf-py|按操作查找 gguf-py 的读取、写入与编辑接口。
function-index|从格式名定位 llama.cpp 的量化、反量化与点积函数。
experiments|查阅构建、格式转换、校准、质量评测与速度测试命令。
glossary|按容器、编码、误差与推理性能查阅术语。
references|核对原书引用的源码、论文、分支和写作时的版本范围。
'''.strip().splitlines()
PY_REGIONS = 'float16 reader fixture formats q4-0 q4-k q6-k iq1-s stq1 ptq1 compare'.split()
FENCE = re.compile(r'^( *)(```)(\w*)\n(.*?)^\1```[ \t]*$', re.M | re.S)


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = '\n'.join(line.rstrip() for line in content.splitlines()).strip() + '\n'
    path.write_bytes(content.encode('utf-8'))


def edits(slug, text):
    # 保留原书的版本口径，修正可直接核对的算术和字节示例。
    if slug == 'why-quantize':
        text = text.replace(r'\times 0.56} \approx 11.2', r'\times 0.5625} \approx 11.9')
        text = text.replace('下面三种语言的实现逻辑完全一致', '这里把混合模型的平均位宽假定为 4.5 bpw，实际值请按第 14 章核算。下面三种语言的实现逻辑完全一致')
        text = text.replace('必须用 <2 bpw 的极限压缩', '较大的模型可能需要低于 2 bpw 的压缩')
        text = text.replace('模型每生成一个 token，几乎都要把整个模型的权重从内存里读一遍', '在小批量、稠密模型、权重放不进高速缓存时，每生成一个 token，通常要从内存读一遍参与计算的权重')
        text = text.replace('第一，端侧解码受内存带宽限制，所以量化能直接换速度。', '第一，端侧解码受带宽限制时，量化有机会提速。')
        text = text.replace('自回归解码是一个带宽受限任务', '本章例子里的自回归解码受带宽限制')
    if slug == 'numbers-and-error':
        text = text.replace(r'\mathrm{round}((x - z)/s)', r'\mathrm{round}(x/s)+z')
        text = text.replace(r'\mathrm{round}\left(\frac{x - z}{s}\right)', r'\mathrm{round}\left(\frac{x}{s}\right)+z')
        text = text.replace('是零点（zero point），决定这一排离散值在数轴上的位置', '是整数零点（zero point），即实数零对应的码值')
        text = text.replace(r'Q4_0 的 \(q = \mathrm{round}(x/d)\) 配和解码端的 \(-8\) 偏移，就属于这一类。', r'Q4_0 以无符号码存储，舍入后还要加 8，解码时再减去 8。')
    if slug == 'container':
        text = text.replace('数值是 22，再写 22', '数值是 20，再写 20').replace('key:     12 00', 'key:     14 00')
        text = text.replace('长度 = 22', '长度 = 20').replace('共 22 字节', '共 20 字节').replace('0c 00 00 00   (= STRING, 12)', '08 00 00 00   (= STRING, 8)')
    if slug == 'q4-0':
        text = text.replace(r'映射到 \(q = 7\)，而 \(q = 15\) 那一端就被浪费了', r'映射到 \(q = 15\)，另一端的码 0 对应 \(-8d\)，超出块内数值范围')
        text = text.replace('多出的约 0.3 GB 不是浪费，而是层次化尺度信息换来的精度', '两种块格式本身都是 4.5 bpw，混合模型的文件大小还受逐张量选型影响')
        start = text.index('尺度带符号时，极值命中码范围端点')
        end = text.index('```', start)
        text = text[:start] + """尺度带符号时，令 v 为块内绝对值最大的非零权重，d = v / (-8)

  输入权重           v           0         -v（假设也出现）
  除以 d            -8           0          8
  加上偏移           0           8         16
  限制在 0…15        0           8         15
  重建权重           v           0         -7v/8

  忽略尺度写入 FP16 时的舍入。只有被选中的一端精确命中。
""" + text[end:]
    if slug == 'byte-layouts':
        text = text.replace('hmask 位为 1 表示 −4 偏移', 'hmask 位为 0 时减 4')
    if slug == 'q5-k':
        text = text.replace(r'\text{（Q4_K）}', r'\text{（Q4\_K）}').replace(r'\text{（Q5_K）}', r'\text{（Q5\_K）}')
    if slug == 'formulas':
        for formula in ['d(2q_i-1)', 'd(q_i-1)']:
            text = text.replace(r'd\cdot(q_i-8)', formula, 1)
        text = text.replace(r'(q_i^{5}-16)+m', r' q_i^{5}+m')
    if slug == 'reference':
        text = text.replace('小端（`<`）是 GGUF 的固定字节序。', '本示例按小端（`<`）解释文件。')
        text = text.replace('**不依赖任何第三方库**（只有标准库 `struct`）', 'C.1–C.9 只使用 Python 标准库')
        text = text.replace('IQ1_S 的 `qh` 高 12 位尺度', 'IQ1_S 的 `qh` 低 12 位索引扩展')
        text = text.replace('把我们的解码器当作', '这里检查 Q4_0、Q4_K 和 Q6_K。IQ1_S 只收录四个演示码本项。把我们的解码器当作')
        text = text.replace('buf[data_offset + t.offset : ...]', 'buf[r.data_offset + t.offset : ...]')
    if slug == 'toolchain':
        text = re.sub(r'^(\*\*C\+\+（用 llama.cpp .+示意）：)$', r'\1**', text, flags=re.M)
    return text


def prose(text):
    # 只在正文转换公式。原书的围栏内含 C# 字符串、转义符和 ASCII 图。
    text = re.sub(r'\\\((.*?)\\\)', lambda m: '$' + m[1].strip() + '$', text)
    # 列表里的公式必须与正文缩进一致，否则下一段会被 MathJax 吞掉。
    def display(m):
        pad = m[1]
        lines = ['$$', *dedent(m[2]).strip().splitlines(), '$$']
        return '\n' + '\n'.join(pad + line for line in lines) + '\n'
    text = re.sub(r'^( *)\\\[(.*?)\\\]', display, text, flags=re.S | re.M)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'^---\s*$', '', text, flags=re.M)
    text = text.replace('`asset/facts-verified.md`', f'[原书核对记录]({UPSTREAM}/blob/{REV}/docs/asset/facts-verified.md)')
    return text


def chapter(slug, body):
    body = edits(slug, body)
    snippets = []
    result = []
    pos = 0
    refs = iter(PY_REGIONS)
    for match in FENCE.finditer(body):
        result.append(prose(body[pos:match.start()]))
        pos = match.end()
        indent, _, lang, code = match.groups()
        if not lang:
            result.append(match.group().replace('```', '```text', 1))
            continue
        if slug == 'reference' and lang == 'python':
            result.append(f'<<< @/public/{BOOK}/code/reference.py#{next(refs)}')
            continue
        region = f'{lang}-{len(snippets)+1}'
        snippets.append(f'# region {region}\n{dedent(code).rstrip()}\n# endregion {region}')
        label = {'cpp': 'C++', 'csharp': 'C#', 'bash': 'Shell'}.get(lang, lang.capitalize())
        result.append(f'\n{indent}<<< @/public/{BOOK}/examples/{slug}.txt#{region}{{{lang}}} [{label}]\n')
    result.append(prose(body[pos:]))
    if slug == 'reference':
        assert next(refs, None) is None
    if snippets:
        notice = f'《GGUF 量化内幕》· Datawhale / 张子辰 · {UPSTREAM} @ {REV}\nCC BY-NC-SA 4.0 · https://creativecommons.org/licenses/by-nc-sa/4.0/\n本站按语言和节次收录的示意片段，独立运行条件请参阅正文。\n'
        write(PUBLIC / 'examples' / f'{slug}.txt', notice + '\n' + '\n\n'.join(snippets))
    return re.sub(r'\n{3,}', '\n\n', ''.join(result)).strip()


def main(src):
    rev = subprocess.check_output(['git', '-C', src, 'rev-parse', 'HEAD'], text=True).strip()
    if rev != REV:
        raise SystemExit(f'请先核对原书版本及许可，当前脚本对应 {REV}')
    pages = []
    for i, row in enumerate(LESSONS):
        slug, goal, *review = row.split('|')
        folder = f'chapter{i+1:02d}' if i < 20 else f'appendix-{chr(97+i-20)}'
        raw = (src / 'docs' / folder / 'index.md').read_text('utf-8')
        header, body = raw.split('\n', 1)
        title = re.sub(r'^# (?:第\d+章|附录 [A-H]) ', '', header).replace('`', '')
        label = f'第 {i+1} 章' if i < 20 else f'附录 {chr(65+i-20)}'
        pages.append((slug, title, label, goal, review, body, folder))

    def link(i):
        slug, title, label = pages[i][:3]
        title = title.replace('_S/_M/_L', '`_S` / `_M` / `_L`')
        return f'[{label} · {title}](./{slug}.md)'

    sidebar = [{'text': 'GGUF 量化内幕', 'items': [{'text': '全书总览', 'link': f'/{BOOK}/'}]}]
    index = ['''---
title: GGUF 量化内幕
description: 从一个量化块的字节布局出发，读懂 GGUF 模型、混合精度和端侧推理。收录 Datawhale 原书 20 章与 8 篇附录。
pageClass: gguf-book
editLink: false
---

<!-- 由 scripts/import-gguf-book.py 生成 -->

# GGUF 量化内幕

**从块量化、K 量化到码本与三值量化**

一个 4 位权重，为什么落到文件里平均要占 4.5 位？从 Q4_0 的 18 个字节出发，跟着一个权重走过打包、读盘、反量化和矩阵乘，再看这些选择怎样影响模型质量和推理速度。

[从第 1 章开始阅读 →](./why-quantize.md) · [查看字节布局](./byte-layouts.md) · [运行 Python 示例](./reference.md)

<GgufMap />

## 怎样读这本书

- **第一次接触量化**，先读[数值基础](./numbers-and-error.md)和[容器结构](./container.md)，再手算一个 [Q4_0 块](./q4-0.md)。
- **正在选模型**，从[混合精度](./mixed-precision.md)看懂文件名，再对照[性能](./performance.md)和[质量评估](./validation.md)设计自己的测试。
- **正在写读取器**，把[字节图](./byte-layouts.md)与 [Python 参考实现](./reference.md)放在一起看，最后检查[跨引擎兼容性](./interoperability.md)。

::: info 关于这个版本
收录 Datawhale《GGUF 量化内幕》公测版（项目负责人张子辰），共 20 章、8 篇附录。本站补充了导读和自测，原书各语言示意片段按节展示。原书的分支状态、类型编号和实测数据有特定版本与设备背景，详见[附录 H](./references.md)。
:::''']
    for part, (start, name) in enumerate(PARTS):
        end = PARTS[part+1][0] if part+1 < len(PARTS) else len(pages)
        items = []
        lines = [f'## {name} {{#part-{part+1}}}', '']
        for i in range(start, end):
            slug, title, label, goal = pages[i][:4]
            items.append({'text': f'{label} · {title}', 'link': f'/{BOOK}/{slug}'})
            lines.append(f'- {link(i)}<br>{goal}')
        sidebar.append({'text': name, 'collapsed': False, 'items': items})
        index.append('\n'.join(lines))
    index.append(f'''## 版本与改动

本站据[原书版本 {REV[:7]}]({UPSTREAM}/tree/{REV})整理。保留原书章节顺序、各语言示例与字符图，调整标题、数学公式、代码排版及章间导航，补充学习目标、常见误区与自测题。第 1–4 章校正带宽算例、零点公式、字符串长度与码值示例，附录 A、B 校正部分解码公式和位标记，附录 C 校订解析器、解码顺序和断言。其余示例与实验依原书收录，未逐项复现。

配合本站 [TinyLLM 的量化章节](/tinyllm/quantization)和 [Strata 的量化章节](/strata-inference/chapters/04-quantization)阅读，可以对照训练、文件与推理引擎三个环节。''')
    write(OUT / 'index.md', '\n\n'.join(index))
    write(ROOT / '.vitepress' / f'{BOOK}-sidebar.json', json.dumps(sidebar, ensure_ascii=False, indent=2))
    for i, (slug, title, label, goal, review, body, folder) in enumerate(pages):
        nav = ['[全书总览](./index.md)']
        if i:
            nav.append(f'[上一篇](./{pages[i-1][0]}.md)')
        if i+1 < len(pages):
            nav.append(f'[下一篇](./{pages[i+1][0]}.md)')
        header = f'{label} · {title}'
        heading = header.replace('_S/_M/_L', '`_S` / `_M` / `_L`')
        content = [f'''---
title: "{header}"
description: "{goal}"
pageClass: gguf-book
outline: 2
editLink: false
---

<!-- 由 scripts/import-gguf-book.py 生成，来源 {REV[:7]} / {folder} -->

# {heading}

{' · '.join(nav)}

::: tip {'本章学习目标' if review else '查阅提示'}
{goal}
:::

<GgufMap active="{slug}" />''']
        if slug == 'reference':
            content.append(f'''::: info 本站校订版 · Python 3.9 及以上
<a href="/{BOOK}/code/reference.py" download>下载完整脚本 reference.py</a>，运行 `python reference.py` 检查手工构造的字节样例。安装 `gguf==0.19.0` 和 `numpy` 后，还可以运行 `python reference.py model.gguf`，抽查本地模型的 Q4_0、Q4_K 和 Q6_K 张量。IQ1_S 仅展示部分码表，三值示例按附录 B 演示布局，未验证特定分支的模型。
:::''')
        body = chapter(slug, body)
        if review:
            warning, question, answer = review
            body, summary = re.split(r'^## (?:4\.6 )?本章小结.*$', body, flags=re.M)
            content.extend([body.strip(), f'::: warning 常见误区\n{warning}\n:::', '## 本章结论\n\n' + summary.strip(), f'''## 检查理解

{question}

<details><summary>参考答案</summary>

{answer}

</details>

## 参考资料

[原书本章]({UPSTREAM}/blob/{REV}/docs/{folder}/index.md) · [公式速查](./formulas.md) · [参考文献与版本说明](./references.md)'''])
        else:
            content.append(body)
        content.append(('继续阅读 ' + link(i+1)) if i+1 < len(pages) else '[回到全书目录 →](./index.md)')
        write(OUT / (slug + '.md'), '\n\n'.join(content))
    print(f'{len(pages)} 篇正文与附录，{len(PARTS)} 组目录')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
