"""运行中文实验，生成带输出的 Notebook、站内预览、SVG 和播放器数据。只需要 Python 3.10+。"""
import argparse
import contextlib
import io
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'docs/public/math-for-llms'
FONT = 'Inter,Segoe UI,Microsoft YaHei,sans-serif'


def dumps(data):
    return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n'


def notebook(slug, title):
    source = (PUBLIC / 'code' / f'{slug}.py').read_text('utf8')
    intro = (f'# {title}\n\n[返回中文讲义](https://lewislau86.github.io/math-for-llms/{slug}.html)'
             ' · Python 3.10+，无外部依赖。先预测输出，再逐格运行并尝试改变输入。\n\n'
             '本站自编实验，配合 RiazML《Math for LLMs》中文译编使用。')
    cells = [dict(cell_type='markdown', metadata={}, source=intro)]
    env = {'__name__': '__main__'}
    for n, block in enumerate(re.split(r'^# %% ', source, flags=re.M)[1:], 1):
        name, code = block.strip().split('\n', 1)
        code = re.sub(r'^# (?:end)?region .*\n?', '', code, flags=re.M).strip()
        heading = f'## {n}. {name}'
        if code.startswith('# 导读：'):
            prompt, code = code.split('\n', 1)
            heading += '\n\n' + prompt.removeprefix('# 导读：')
        cells.append(dict(cell_type='markdown', metadata={}, source=heading))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(compile(code, f'{slug}.py:cell-{n}', 'exec'), env)
        outputs = [dict(output_type='stream', name='stdout', text=out.getvalue())] if out.tell() else []
        cells.append(dict(cell_type='code', execution_count=n, metadata={}, source=code, outputs=outputs))
    meta = {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}}
    return dict(nbformat=4, nbformat_minor=4, metadata=meta, cells=cells), env


def preview(slug, title, nb):
    lesson = f'/math-for-llms/{slug}'
    parts = [f'''---
title: "{title}（Notebook 在线预览）"
search: false
editLink: false
prev: false
next: false
pageClass: math-book
---

<!-- 本页由 scripts/build-math-for-llms.py 根据 Notebook 自动生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回讲义]({lesson}) · <a href="/math-for-llms/notebooks/{slug}.ipynb" download>下载 .ipynb</a> · <a href="/math-for-llms/code/{slug}.py" download>下载 .py</a>

下方展示每个代码单元和保存的输出。要修改参数，请下载 .ipynb，用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
:::''']
    for cell in nb['cells']:
        source = cell['source']
        if cell['cell_type'] == 'markdown':
            source = source.replace(f'https://lewislau86.github.io{lesson}.html', lesson)
            parts.append(f'::: v-pre\n{source}\n:::')
        else:
            parts.append(f'<p class="nb-label">In [{cell["execution_count"]}]</p>')
            parts.append(f'```python\n{source}\n```')
            for output in cell['outputs']:
                parts.append('```text\n' + output['text'].removesuffix('\n') + '\n```')
    parts.append(f'[返回《{title}》]({lesson}) · [全书目录](/math-for-llms/)')
    return '\n\n'.join(parts) + '\n'


def label(x, y, text, size=19, color='#1e293b', weight=500):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="middle">{text}</text>')


def rect(x, y, w, h, fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}"/>'


def svg(title, h, parts):
    return '\n'.join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 {h}" '
                      f'font-family="{FONT}" role="img"><title>{title}</title>',
                      rect(0, 0, 660, h, '#f8fafc'), *parts, '</svg>', ''])


def layout(d):
    rows = [(22, 76, '符号', d['s'], '负号', '#b45309'),
            (106, 172, '指数', d['e'], f"{int(d['e'], 2)} − 127 = 3", '#2563eb'),
            (286, 352, '小数字段', d['f'], '补回前导 1 → 1.101101₂', '#0f766e')]
    parts = [label(330, 36, f"FP32  ·  {d['decoded']}  →  {hex(d['word'])}", 23, weight=650)]
    for x, w, name, bits, meaning, color in rows:
        center = x + w/2
        parts += [label(center, 78, f'{name} {len(bits)}', 18, color, 600),
                  rect(x, 94, w, 52, color), label(center, 127, bits, 20, 'white', 600),
                  label(center, 181, meaning, 18, color)]
    parts.append(label(330, 230, '−1.101101₂ × 2³  =  −1101.101₂  =  −13.625', 22, weight=600))
    return svg('FP32 的符号、指数字段和小数字段', 258, parts)


def heatmap(d):
    parts = [label(330, 38, '因果注意力 · 每一行只读到自己为止', 23, weight=650)]
    for i, row in enumerate(d['matrix']):
        y = 92 + 68*i
        parts += [label(218 + 155*i, 76, f'键 {i+1}'), label(80, y + 38, f'查询 {i+1}')]
        for j, a in enumerate(row):
            x = 146 + 155*j
            color = '#e2e8f0' if j > i else ('#0f766e' if a >= 0.5 else '#ccfbf1')
            parts += [rect(x, y, 144, 57, color),
                      label(x+72, y+37, '屏蔽' if j > i else f'{a:.4f}', 21,
                            'white' if a >= 0.5 else '#334155', 600)]
    parts.append(label(330, 327, '灰格权重为零 · 颜色较深的可见位置权重更高', 18))
    return svg('三个查询位置的注意力权重', 355, parts)


def mask_grid(d):
    parts = [label(330, 36, '行是查询，列是键 · 只读同文档的前缀', 23, weight=650)]
    for i, token in enumerate(d['tokens'], 1):
        x, y = 78 + 84*i, 59 + 46*i
        parts += [label(x+39, 85, f'{i} {token}'), label(83, y+28, f"{d['docs'][i-1]} · {i} {token}")]
        for j in sorted(d['U']):
            ok = (i, j) in d['visible']
            color = ('#2563eb' if d['docs'][i-1] == '甲' else '#0f766e') if ok else '#e2e8f0'
            parts += [rect(78+84*j, y, 78, 40, color),
                      label(117+84*j, y+28, '读' if ok else '–', 21, 'white' if ok else '#64748b')]
    parts.append(label(330, 417, f"有色格共 {len(d['visible'])} 个 · 两个三角形之间没有通路", 20))
    return svg('两个文档的可见位置', 446, parts)


def mapping(d):
    parts = [label(330, 38, '从词元到向量 · 沿连线反向找原像', 23, weight=650)]
    targets = {v: 110 + 110*i for i, v in enumerate(sorted(d['image'], reverse=True))}
    for i, (token, vec) in enumerate(d['table'].items()):
        y = 84 + 78*i
        parts.extend([rect(75, y-27, 128, 54, '#dbeafe'), label(139, y+8, token, 24),
                      f'<path d="M203 {y} L395 {targets[vec]}" stroke="#2563eb" stroke-width="3"/>'])
    for vec, y in targets.items():
        parts += [rect(395, y-27, 180, 54, '#0f766e'), label(485, y+8, str(vec), 23, 'white')]
    parts.append(label(330, 314, f"输入有 {len(d['table'])} 个，实际到达的向量有 {len(targets)} 个", 20))
    return svg('嵌入表中的碰撞', 340, parts)


def likelihood(d):
    from fractions import Fraction
    from math import prod
    parts = [label(330, 38, '同一段前缀 · 上面做乘法，下面做加法', 23, weight=650)]
    for row, name in enumerate(['步数', '概率', '比特']):
        parts.append(label(70, 96 + row*77, name, 22))
    for i in range(len(d['probs'])+1):
        x = 163 + i*106
        parts.append(label(x, 96, i, 22))
        for y, color, value in [(136, '#2563eb', Fraction(prod(d['probs'][:i]))),
                                (213, '#0f766e', int(sum(d['bits'][:i])))]:
            parts += [rect(x-47, y, 94, 57, color), label(x, y+37, value, 22, 'white', 600)]
    parts.append(label(330, 317, '逐列对照：累计比特 = −log₂（前缀概率）', 21))
    return svg('前缀概率与累计信息量', 346, parts)


def contraction(d):
    parts = [label(330, 38, '固定一行查询和一行键，沿特征轴相乘', 23, weight=650)]
    for row, (name, values) in enumerate([('查询 2', d['Q'][1]), ('键 3', d['K'][2]), ('逐项乘积', d['terms'])]):
        y = 66 + row*67
        parts.append(label(96, y+34, name, 22))
        for i, value in enumerate(values):
            x = 190 + i*147
            parts += [rect(x, y, 123, 50, ['#dbeafe', '#ccfbf1', '#ffedd5'][row]),
                      label(x+61, y+34, value, 24)]
    parts += [label(330, 308, f"沿列求和 → 分数表第 2 行第 3 列 = {d['scores'][1][2]}", 22, '#0f766e', 650)]
    return svg('点积消去特征轴', 338, parts)


def invariant(d):
    parts = [label(330, 39, '每次读入一项，旧分子和旧分母一起换算', 23, weight=650)]
    for x, name in zip([91, 233, 375, 545], ['输入 (分数, 值)', '最大值', '分母', '分子']):
        parts.append(label(x, 88, name))
    for i, ((s, v), (m, den, num)) in enumerate(zip(d['pairs'], d['states'], strict=True)):
        y = 106 + i*61
        changed = i > 0 and m > d['states'][i-1][0]
        parts += [label(91, y+33, f'({s}, {v})', 22), rect(175, y, 116, 48, '#ffedd5' if changed else '#e2e8f0'),
                  label(233, y+33, m, 22), rect(303, y, 321, 48, '#ccfbf1'),
                  label(375, y+33, f'{den:g}', 22), label(545, y+33, f'{num:g}', 22)]
    parts.append(label(330, 385, '橙色表示最大值上升 · 每行的输出为分子除以分母', 20))
    return svg('在线加权平均的状态变化', 415, parts)


def segment(a, b, color='#64748b', width=2, dashed=False):
    dash = ' stroke-dasharray="6 5"' if dashed else ''
    return (f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" '
            f'stroke="{color}" stroke-width="{width}" stroke-linecap="round"{dash}/>')


def point(pos, color):
    return f'<circle cx="{pos[0]}" cy="{pos[1]}" r="6" fill="{color}"/>'


def projection(d):
    def screen(v):
        return 152 + 100*v[0], 373 - 100*v[1]

    origin, x, p = map(screen, [(0, 0), d['x'], d['p']])
    parts = [label(330, 36, '离输入最近的点在哪里？', 23, weight=650)]
    for i in range(4):
        parts += [segment(screen((i, 0)), screen((i, 3)), '#e2e8f0'),
                  segment(screen((0, i)), screen((3, i)), '#e2e8f0')]
    parts += [segment(origin, screen((3, 3)), '#0f766e', 4),
              segment(origin, x, '#2563eb', 4), segment(p, x, '#b45309', 3, True),
              segment((p[0]-10, p[1]+10), (p[0], p[1]+20)),
              segment((p[0], p[1]+20), (p[0]+10, p[1]+10)),
              point(p, '#0f766e'), point(x, '#2563eb'), label(130, 396, '原点'),
              label(255, 133, f"投影 ({d['p'][0]:g}, {d['p'][1]:g})", 21, '#0f766e'),
              label(530, 301, f"输入 {d['x']}", 21, '#2563eb'),
              label(530, 217, f"残差 ({d['r'][0]:g}, {d['r'][1]:g})", 20, '#b45309'),
              label(530, 91, '直线 y = x', 19, '#0f766e')]
    return svg('投影和垂直残差', 420, parts)


def columns(d):
    parts = [label(330, 37, '同一组输出，沿两列分别累加', 23, weight=650)]
    for j, (col, value) in enumerate(zip(d['cols'], d['x'], strict=True)):
        x = 104 + j*218
        parts.append(label(x, 84, f'{value} × 第 {j+1} 列', 21))
        for i, entry in enumerate(col):
            y = 102 + i*62
            parts += [rect(x-66, y, 132, 49, ['#dbeafe', '#ccfbf1'][j]),
                      label(x, y+33, f'{value} × {entry}', 23)]
    parts.append(label(544, 84, '输出', 21))
    for i, result in enumerate(d['y']):
        y = 102 + i*62
        parts += [label(212, y+33, '+', 24), label(434, y+33, '=', 24),
                  rect(478, y, 132, 49, '#0f766e'), label(544, y+33, result, 23, 'white')]
    parts.append(label(330, 319, '横读一行是点积，竖读一列是一个输入的贡献', 20))
    return svg('矩阵乘向量的两种读法', 348, parts)


def fitting(d):
    target, solution = d['b'], d['fit']
    fitted = [d['dot'](row, solution) for row in d['A']]
    parts = [label(330, 38, '三条记录有冲突，怎样分担误差？', 23, weight=650),
             label(255, 83, '记录', 20), label(401, 83, '拟合', 20), label(548, 83, '记录 − 拟合', 20)]
    for i, name in enumerate(['第一项', '第二项', '两项之和']):
        y = 102 + i*69
        parts += [label(99, y+35, name, 21)]
        for j, val in enumerate([target[i], fitted[i], d['res'][i]]):
            x = 255 + j*146
            parts += [rect(x-58, y, 116, 54, ['#dbeafe', '#ccfbf1', '#ffedd5'][j]),
                      label(x, y+36, str(val), 24)]
    parts.append(label(330, 344, f"三项残差的平方和 = {d['dot'](d['res'], d['res'])}", 21, '#0f766e', 650))
    return svg('最小二乘解的三项残差', 375, parts)


def orientation(d):
    parts = [label(330, 39, '固定第一条边，第二条边穿过它', 23, weight=650)]
    for i, (t, det) in enumerate(d['shapes'][1::2]):
        x, y = 48 + 218*i, 264
        a, b = (x+65, y-65), (x+65, y-65*t)
        tip = (x+130, y-65*(1+t))
        color = ['#b45309', '#64748b', '#0f766e'][i]
        poly = ' '.join(f'{u},{v}' for u, v in [(x,y), a, tip, b])
        parts += [f'<polygon points="{poly}" fill="{color}" fill-opacity=".13" stroke="{color}" stroke-width="2"/>',
                  segment((x,y), a, '#2563eb', 5), segment((x,y), b, color, 3, True),
                  point(a, '#2563eb'), point(b, color), label(x+65, 302, f't = {t}', 21),
                  label(x+65, 337, f'det = {det}', 22, color, 650)]
    parts.append(label(330, 382, '蓝色实线为第一列，虚线为第二列', 20))
    return svg('行列式从负到正，中间共线', 410, parts)


def rank_columns(d):
    parts = [label(330, 40, '第三列能用前两列相加得到', 23, weight=650)]
    for j, col in enumerate(zip(*d['M'])):
        x = 118 + 212*j
        parts.append(label(x, 88, '主元列' if j in d['pivots'] else '依赖列', 20))
        for i, v in enumerate(col):
            y = 107 + 61*i
            parts += [rect(x-63, y, 126, 50, ['#dbeafe', '#ccfbf1', '#ffedd5'][j]),
                      label(x, y+34, v, 23)]
    parts += [label(224, 206, '+', 30), label(436, 206, '=', 30),
              label(330, 322, f"列数 {len(d['M'][0])} · 秩 {len(d['pivots'])} · 自由变量 {len(d['M'][0])-len(d['pivots'])}", 21)]
    return svg('三列中有两列线性无关', 355, parts)


def fibers(d):
    parts = [label(330, 38, '沿零空间移动，输出留在同一点', 23, weight=650)]
    shortest_sq = str(int(d['dot'](d['shortest'], d['shortest'])))
    for i, frame in enumerate(d['frames'][2:5]):
        _, x, y, sq = [v for _, v in frame['cells']]
        pos = 73 + i*79
        parts += [segment((222, pos+25), (432, 177), '#64748b', 2),
                  rect(38, pos, 184, 50, '#ccfbf1' if sq == shortest_sq else '#dbeafe'),
                  label(130, pos+33, x, 22)]
    parts += [rect(432, 151, 189, 52, '#0f766e'), label(526, 186, y, 23, 'white'),
              label(330, 331, '每次加上同一个零空间向量 · 浅绿色标出最短解', 20)]
    return svg('不同输入映射到同一输出', 365, parts)


def main(check):
    for slug, title, draw in [('number-systems', '数系与数值表示', layout),
                              ('sets-and-logic', '集合与逻辑', mask_grid),
                              ('functions-and-mappings', '函数与映射', mapping),
                              ('sums-and-products', '求和与连乘记号', likelihood),
                              ('index-notation', '爱因斯坦求和约定与指标记号', contraction),
                              ('proof-techniques', '证明方法', invariant),
                              ('vectors', '向量与空间', projection),
                              ('matrix-operations', '矩阵运算', columns),
                              ('linear-systems', '线性方程组', fitting),
                              ('determinants', '行列式', orientation),
                              ('matrix-rank', '矩阵的秩', rank_columns),
                              ('subspaces', '向量空间与子空间', fibers),
                              ('attention', '注意力机制的数学原理', heatmap)]:
        nb, env = notebook(slug, title)
        if check:
            lesson = (ROOT / 'docs/math-for-llms' / f'{slug}.md').read_text('utf8')
            stdout = ''.join(o['text'] for cell in nb['cells'] for o in cell.get('outputs', []))
            for block in re.findall(r'^```text\n(.*?)\n```$', lesson, re.M | re.S):
                if f'\n{block}\n' not in '\n' + stdout:
                    raise SystemExit(f'{slug} 的正文输出与 Notebook 不符：{block}')
        outputs = {PUBLIC / 'notebooks' / f'{slug}.ipynb': dumps(nb),
                   ROOT / 'docs/math-for-llms/notebooks' / f'{slug}.md': preview(slug, title, nb),
                   PUBLIC / 'figures' / f'{slug}.svg': draw(env),
                   ROOT / 'scripts/data' / f'math-{slug}.json': dumps(env['frames'])}
        for path, content in outputs.items():
            if check:
                if path.read_text('utf8') != content:
                    raise SystemExit(f'需要重新生成：{path}')
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding='utf8', newline='\n')
        print(slug, len(env['frames']), 'frames')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    main(parser.parse_args().check)
