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

下方展示每个代码单元和保存的输出。点击页面上方的「打开实验室」可在浏览器中修改和运行代码，也可下载 .ipynb 用 Jupyter 打开或上传到 [Colab](https://colab.research.google.com/)。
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


def eigendirections(d):
    parts = [label(330, 35, '同一个矩阵，两条不转弯的直线', 23, weight=650)]
    for j, (v, t) in enumerate(zip(d['axes'], d['roots'])):
        x, y = 160 + 340*j, 166
        def pos(k):
            return x+33*k*v[0], y-33*k*v[1]
        parts += [segment(pos(-3), pos(3), '#94a3b8', 2, True),
                  segment((x-125, y), (x+125, y), '#cbd5e1'),
                  segment((x, y-104), (x, y+104), '#cbd5e1'),
                  segment(pos(0), pos(t), '#0f766e', 8),
                  segment(pos(0), pos(1), '#2563eb', 4),
                  point(pos(0), '#64748b'), point(pos(t), '#0f766e'),
                  label(x, 302, f'{v}  →  {d["mv"](d["G"], v)}', 21),
                  label(x, 336, f'特征值  {t:g}', 22, '#0f766e', 650)]
    return svg('两条特征方向的伸长倍数', 359, parts)


def singular_axes(d):
    parts = [label(330, 38, '单位圆映成输出平面内的椭圆', 23, weight=650)]
    for i, axes in enumerate([(1, 1), d['sigma']]):
        x, y = 145 + 307*i, 170
        a, b = [round(92*t, 3) for t in axes]
        parts += [f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="#dbeafe" stroke="#2563eb" stroke-width="2"/>',
                  segment((x-a, y), (x+a, y), '#0f766e', 4),
                  segment((x, y-b), (x, y+b), '#b45309', 4),
                  label(x, 301, f'半轴  {axes[0]:.4g}  和  {axes[1]:.4g}', 21)]
    parts += [label(263, 178, '→', 30), label(330, 349, '分别用右、左奇异向量作坐标轴', 20)]
    return svg('奇异值决定输出椭圆的两条半轴', 375, parts)


def principal_axes(d):
    def pos(row):
        return (222+102*(row[0]-d['mean'][0]), 191-102*(row[1]-d['mean'][1]))
    parts = [label(330, 39, '把六个点投到一条穿过均值的直线上', 23, weight=650),
             segment((82, 191), (362, 191), '#cbd5e1'), segment((222, 61), (222, 321), '#cbd5e1'),
             segment((92, 321), (352, 61), '#0f766e', 3)]
    for a, b in zip(d['samples'], d['recon']):
        parts += [segment(pos(a), pos(b), '#b45309', 2, True), point(pos(b), '#0f766e'), point(pos(a), '#2563eb')]
    parts += [point(pos(d['mean']), '#1e293b'), label(493, 105, '蓝点 · 原样本', 21, '#2563eb'),
              label(493, 155, '绿点 · 重建值', 21, '#0f766e'), label(493, 205, '虚线 · 残差', 21, '#b45309'),
              label(493, 255, '黑点 · 均值', 21), label(330, 363, '两个端点原样保留，其余四个点两两重合', 20)]
    return svg('中心化后的主轴和正交投影', 391, parts)


def coordinates(d):
    parts = [label(330, 37, '两组坐标，同一组读数', 23, weight=650)]
    for i, (v, caption) in enumerate([(d['x'], '原坐标乘 A'), (tuple(map(int, d['coords'])), '新坐标乘 AP')]):
        y = 108 + i*132
        parts += [rect(42, y-29, 151, 58, ['#dbeafe', '#ccfbf1'][i]), label(117, y+8, str(v), 23),
                  segment((199, y), (408, y)), label(297, y-17, caption, 20),
                  segment((408, y), (432, 174)), point((432, 174), '#64748b')]
    parts += [rect(439, 144, 191, 60, '#0f766e'), label(534, 182, d['measure'](d['x']), 23, 'white'),
              label(330, 319, 'P 把新坐标换回原坐标，再交给 A', 20)]
    return svg('换基前后的两条计算路径', 346, parts)


def orthogonal_split(d):
    a, b = d['a'], d['b']
    h = d['dot'](b, d['q1'])
    v = d['dot'](b, d['q2'])
    start = (76, 302)
    foot = (76+172*h, 302)
    tip = (foot[0], 302-172*v)
    end = (76+172*d['dot'](a, d['q1']), 302)
    parts = [label(330, 38, '沿第一列扣掉投影，留下垂直分量', 23, weight=650),
             segment(start, end, '#2563eb', 5), segment(start, tip, '#64748b', 4),
             segment(start, foot, '#b45309', 5), segment(foot, tip, '#0f766e', 5),
             segment((foot[0]+18, 302), (foot[0]+18, 284)), segment((foot[0], 284), (foot[0]+18, 284)),
             label(107, 180, 'b', 24), label(338, 309, 'a', 24, '#2563eb'),
             label(488, 119, f'原长度  {d["hypot"](*b):.4f}', 21),
             label(488, 178, f'投影长度  {h:.4f}', 21, '#b45309'),
             label(488, 237, f'剩余长度  {v:.4f}', 21, '#0f766e'),
             label(330, 360, '图中横纵方向分别沿第一、第二根单位正交轴', 20)]
    return svg('第二列的正交分解', 387, parts)


def directional_gain(d):
    parts = [label(330, 38, '同样长的输入，输出长度随方向变化', 23, weight=650)]
    for i, (angle, gain) in enumerate(d['gains']):
        x, h = 66+44*i, 124*gain
        color = '#0f766e' if abs(gain-max(d['sigma'])) < 1e-10 else '#2563eb'
        parts.append(rect(x-14, 292-h, 28, h, color))
        if i % 3 == 0:
            parts += [label(x, 321, f'{angle}°'), label(x, 282-h, f'{gain:.3f}', 18, color)]
    parts += [segment((40, 292), (620, 292)), label(330, 369, '横轴为输入方向角，柱高为输出与输入的长度比', 20)]
    return svg('单位输入在和方向上放大最多', 397, parts)


def definiteness(d):
    parts = [label(330, 39, '沿两条单位特征方向读取二次型', 23, weight=650),
             label(330, 81, '蓝色为和方向，橙色为差方向', 20)]
    for j, frame in enumerate([d['frames'][1], d['frames'][3], d['frames'][-1]]):
        x = 119+211*j
        t, _, small, kind = [v for _, v in frame['cells']]
        for dx, value, color in [(-30, 2+float(t), '#2563eb'), (30, float(small), '#b45309')]:
            y = 256-26*value
            parts += [segment((x+dx, 256), (x+dx, y), color, 11), point((x+dx, y), color),
                      label(x+dx, y-14 if value >= 0 else y+28, f'{value:g}', 20, color)]
        parts += [segment((x-79, 256), (x+79, 256)), label(x, 344, f't = {t}', 20), label(x, 378, kind, 21)]
    return svg('最小特征值越过零的三种情形', 403, parts)


def elimination(d):
    parts = [label(330, 38, '正交反射逐列消去下三角元素', 23, weight=650)]
    initial = [list(row)+[t] for row, t in zip(d['A'], d['z'])]
    for k, rows in enumerate([initial, *d['steps']]):
        x = 109 + 221*k
        parts.append(label(x, 85, ['原始读数', '第一次反射', '第二次反射'][k], 21))
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                cx, y = x+(j-1)*66, 101+57*i
                bg = '#ffedd5' if j == 2 else ('#ccfbf1' if i > j and j < k else '#dbeafe')
                parts += [rect(cx-31, y, 62, 48, bg), label(cx, y+31, f'{round(val, 2)+0.:.2f}', 17)]
    parts.append(label(330, 307, '绿色为消去的位置，橙色为同步变换的右端', 20))
    return svg('增广矩阵在两次反射后的数值', 337, parts)


def curve(xy, f, lo, hi, color='#2563eb'):
    coords = []
    for i in range(121):
        x = lo + (hi-lo)*i/120
        u, v = xy(x, f(x))
        coords.append(f'{u:.2f},{v:.2f}')
    return f'<polyline points="{" ".join(coords)}" fill="none" stroke="{color}" stroke-width="4"/>'


def temperature_curves(d):
    xy = lambda g, p: (265+101*g, 304-218*p)
    parts = [label(330, 38, '同样的分差，低温让选择更陡', 23, weight=650),
             segment(xy(-2, 0), xy(2, 0)), segment(xy(0, 0), xy(0, 1)),
             segment(xy(-2, .5), xy(2, .5), dashed=True)]
    for p in (0, .5, 1):
        parts.append(label(32, xy(0, p)[1]+7, f'{p:g}'))
    for g in (-2, -1, 0, 1, 2):
        parts.append(label(xy(g, 0)[0], 333, str(g)))
    for t, color in zip((.25, 1, 10), ('#0f766e', '#2563eb', '#b45309')):
        f = lambda g: d['probability'](g, t)
        parts += [curve(xy, f, -2, 2, color), label(554, xy(2, f(2))[1]+(15 if t == 1 else 4), f'T = {t:g}', 21, color)]
    parts += [point(xy(0, .5), '#1e293b'), label(330, 381, '横轴为甲减乙的分差，纵轴为甲的概率', 20)]
    return svg('三条概率曲线经过同一个平局点', 410, parts)


def loss_tangent(d):
    x, f, h = d['w'], d['loss'], d['steps'][0]
    xy = lambda v, y: (60+386*(v-.5), 323-348*y)
    parts = [label(330, 39, '在同一个权重处比较切线与割线', 23, weight=650),
             segment(xy(.5, 0), xy(1.5, 0)), segment(xy(.5, 0), xy(.5, .75)),
             curve(xy, f, .5, 1.5), label(526, 98, '损失曲线', 20, '#2563eb')]
    for j, (m, color, name) in enumerate([(d['slope'], '#0f766e', '切线'),
                                         (d['differences'](f, x, h)[0], '#b45309', '右侧割线')]):
        parts += [segment(xy(.5, f(x)-h*m), xy(1.5, f(x)+h*m), color, 3, j == 1),
                  label(537, 155+j*94, name, 21, color), label(537, 186+j*94, f'{m:.6f}', 20, color)]
    for v in (.5, 1, 1.5):
        parts += [point(xy(v, f(v)), '#1e293b'), label(xy(v, 0)[0], 352, str(v))]
    parts.append(label(330, 397, '横轴为权重，纵轴为损失，右侧标出两条直线的斜率', 19))
    return svg('右侧割线比切线平缓', 425, parts)


def integral_bounds(d):
    f, a, b, n = d['rate'], d['a'], d['b'], 4
    left, right = d['rectangles'](f, n)
    parts = [label(330, 38, '用四个矩形估计损失的降幅', 23, weight=650)]
    for j, (name, area, fill) in enumerate([('左端和', left, '#fed7aa'), ('右端和', right, '#99f6e4')]):
        start = 44+326*j
        xy = lambda w, y: (start+246*(w-a)/(b-a), 298-174*y)
        parts.append(label(start+123, 88, f'{name}  {area:.6f}', 21))
        for i in range(n):
            x, y = xy(a+i*(b-a)/n, f(a+(i+j)*(b-a)/n))
            parts.append(f'<rect x="{x}" y="{y:.2f}" width="{246/n}" height="{298-y:.2f}" fill="{fill}" stroke="white"/>')
        parts += [segment(xy(a, 0), xy(b, 0)), segment(xy(a, 0), xy(a, 1)), curve(xy, f, a, b),
                  label(start, 330, str(a)), label(start+246, 330, str(b))]
    parts.append(label(330, 375, f'蓝线为下降速率，曲线下的面积约为 {d["exact"]:.6f}', 20))
    return svg('递减函数的左端矩形高估面积，右端矩形低估面积', 402, parts)


def series_error(d):
    from math import log10
    parts = [label(330, 38, '近似甲的概率，误差落在界内了吗？', 23, weight=650),
             label(198, 82, '蓝点 · 绝对误差', 20, '#2563eb'), label(454, 82, '橙点 · 余项给出的界', 20, '#b45309')]
    for k in range(0, 7, 2):
        y = 117+39*k
        parts += [label(62, y+7, f'1e−{k}' if k else '1'), segment((114, y), (618, y), '#cbd5e1')]
    for i in range(len(d['frames'])):
        x = 126+60*i
        r = d['polynomial'](-d['gap'], i)
        error = abs(1/(1+r)-d['truth'])
        bound = d['gap']**(i+1) / d['factorial'](i+1)
        top, bottom = [117-39*log10(v) for v in (bound, error)]
        parts += [segment((x, top), (x, bottom)), point((x, top), '#b45309'),
                  point((x, bottom), '#2563eb'), label(x, 385, str(i))]
    parts.append(label(330, 430, '横轴为最高次数，纵轴每向下一格缩小一百倍', 20))
    return svg('低阶近似的误差可能先增大，随后迅速缩小', 457, parts)


def gradient_steps(d):
    base = d['base']
    x = lambda value: 155 + 2400*(value-.25)
    parts = [label(330, 38, '走同样长的一步，损失落在哪里？', 23, weight=650),
             label(x(base), 82, f'起点 {base:.4f}', 19),
             segment((x(base), 95), (x(base), 338), dashed=True)]
    for i, (name, _, _, slope, value) in enumerate(d['directions']):
        y = 118 + i*50
        color = '#0f766e' if slope < 0 else '#b45309' if slope > 0 else '#2563eb'
        parts += [label(76, y+7, name), segment((154, y), (493, y), '#e2e8f0'),
                  segment((x(base), y), (x(value), y), color, 5), point((x(value), y), color),
                  label(573, y+7, f'{value:.6f}', 20, color, 600)]
    parts.append(label(330, 375, '向左损失降低 · 向右损失升高', 19))
    return svg('沿五个单位方向各走一步后的损失', 404, parts)


def derivative_tables(d):
    parts = [label(330, 38, '输入相同，输出不同', 23, weight=650)]
    for offset, key, title, names, note in [
            (0, 'J', 'J · 概率的变化', ['甲', '乙'], '每一列的和为零'),
            (320, 'H', 'H · 梯度的变化', ['∂w', '∂b'], '两个混合偏导相等')]:
        parts += [label(offset+170, 86, title, 21, weight=600),
                  label(offset+170, 295, note, 19)]
        for i, row in enumerate(d[key]):
            y = 141+62*i
            parts += [label(offset+46, y+34, names[i]), label(offset+126+116*i, 127, ['w', 'b'][i])]
            for j, value in enumerate(row):
                color = ('#2563eb' if i == 0 else '#b45309') if key == 'J' else (
                    '#0f766e' if i != j else '#475569')
                x = offset + 71 + 116*j
                parts += [rect(x, y, 110, 54, color), label(x+55, y+34, f'{value:.5f}', 19, 'white', 600)]
    return svg('概率的雅可比矩阵与损失的海森矩阵', 325, parts)


def backward_branches(d):
    parts = [label(330, 36, '沿两条支路回传到同一个分差', 23, weight=650),
             rect(198, 58, 264, 48, '#e2e8f0'), label(330, 90, '均值的起始梯度为 1', 20)]
    for i, (name, branch, color, param, grad) in enumerate([
            ('甲', d['from_a'], '#b45309', '权重', d['dw']),
            ('乙', d['from_b'], '#2563eb', '偏置', d['db'])]):
        x = 168 + i*324
        parts += [segment((330, 106), (x, 154), color, 3),
                  rect(x-128, 154, 256, 55, color),
                  label(x, 189, f'{name} 贡献 {branch:+.6f}', 21, 'white', 600),
                  segment((x, 209), (330, 262), color, 3),
                  segment((330, 316), (x, 370), '#0f766e', 3),
                  rect(x-128, 370, 256, 54, '#ccfbf1'),
                  label(x, 405, f'{param}梯度 {grad:.6f}', 20, '#0f766e', 600)]
    parts += [rect(189, 262, 282, 54, '#0f766e'),
              label(330, 297, f"分差梯度 {d['dg']:.6f}", 21, 'white', 600),
              label(330, 245, '相加', 17), label(172, 343, '× 2'), label(488, 343, '× 1')]
    return svg('共享分差先收齐两条贡献，再传给两个参数', 448, parts)


def value_bound(d):
    xy = lambda c, value: (300+206*c, 330-420*(value-.65))
    c, _, _, slope, value = d['cases'][-2]
    parts = [label(330, 37, '分差下界如何影响最小代价？', 23, weight=650),
             label(298, 86, f'下界 {c:g} 处的斜率为 {slope:.6f}', 20, '#b45309', 600)]
    for v in [.7, .8, .9, 1, 1.1, 1.2]:
        parts += [segment(xy(-1, v), xy(1.5, v), '#e2e8f0'), label(53, xy(0, v)[1]+6, f'{v:.1f}', 17)]
    parts += [curve(xy, d['optimum'], -1, 1.5),
              segment(xy(c, value), xy(c, .65), dashed=True),
              segment(xy(.5, value-.5*slope), xy(1.5, value+.5*slope), '#b45309', 3)]
    for bound, _, _, _, v in d['cases']:
        parts += [point(xy(bound, v), '#b45309' if bound == c else '#2563eb'),
                  label(xy(bound, v)[0], 359, f'{bound:g}')]
    parts.append(label(330, 401, '横轴为分差下界 · 纵轴为最小目标值', 19))
    return svg('下界为正时，最小目标值随下界增加', 430, parts)


def ad_modes(d):
    parts = [label(330, 38, '同一段计算，两种求导顺序', 23, weight=650)]
    for i, (name, color, arrow, values) in enumerate([
            ('前向 · 送入一个方向', '#2563eb', '→',
             [('输入方向', str(d['seeds'][0])), ('分差变化率', str(2*d['seeds'][0][0]+d['seeds'][0][1])), ('损失变化率', f"{d['forward'][0]:.6f}")]),
            ('反向 · 收集全部偏导', '#0f766e', '←',
             [('权重与偏置', f"{d['w'].grad:.4f}, {d['b'].grad:.4f}"),
              ('分差梯度', f"{d['b'].grad:.6f}"), ('损失种子', f"{d['result'].grad:g}")])]):
        y = 110 + 156*i
        parts.append(label(330, y-22, name, 21, color, 600))
        for j, (key, val) in enumerate(values):
            x = 116 + 214*j
            parts += [rect(x-90, y, 180, 88, color), label(x, y+33, key, 19, 'white'),
                      label(x, y+68, val, 20, 'white', 600)]
            if j:
                parts.append(label(x-107, y+52, arrow, 25, color, 600))
    return svg('前向传播方向导数，反向累加梯度', 382, parts)


def count_steps(d):
    parts = [label(330, 38, '甲的个数  ·  从单格概率到累计概率', 23, weight=650),
             label(146, 84, '计数与概率质量', 20, '#2563eb', 600),
             label(461, 84, '累计分布 F(x)', 20, '#0f766e', 600)]
    for k, mass in enumerate(d['mass']):
        y = 114 + 69*k
        parts += [rect(30, y, 232, 55, '#dbeafe'), label(77, y+35, f'{k} 次'),
                  label(181, y+35, str(mass), 22, '#2563eb', 650)]
    xy = lambda x, y: (359+108*x, 310-178*float(y))
    parts += [segment(xy(-0.4, 0), xy(2.5, 0)), segment(xy(-0.4, 0), xy(0, 0), '#0f766e', 4)]
    for k in range(3):
        val = d['cdf'](k)
        x, y = xy(k, val)
        parts += [segment(xy(k, d['cdf'](k-1)), (x, y), dashed=True),
                  segment((x, y), xy(min(k+1, 2.5), val), '#0f766e', 4),
                  f'<circle cx="{x}" cy="{xy(k, d["cdf"](k-1))[1]}" r="5" fill="#f8fafc" stroke="#0f766e" stroke-width="2"/>',
                  point((x, y), '#0f766e'), label(x+36, y-14, str(val), 19, '#0f766e', 600),
                  label(x, 340, str(k))]
    parts.append(label(330, 386, '甲乙与乙甲都计一次，落在同一个台阶上', 20))
    return svg('计数的概率质量和累计分布', 414, parts)


def binomial_bars(d):
    parts = [label(330, 38, f"独立重采样 {d['n']} 次  ·  每次甲的概率为 {d['p']}", 23, weight=650),
             segment((39, 300), (621, 300))]
    for k, p in enumerate(d['counts']):
        x, h = 100+115*k, p*540
        color = '#0f766e' if abs(p-max(d['counts'])) < 1e-12 else '#2563eb'
        parts += [rect(x-37, 300-h, 74, h, color), label(x, 284-h, f'{p:.4f}', 21, color, 600),
                  label(x, 335, f'{k} 次')]
    parts.append(label(330, 386, '柱高表示出现对应次数的所有顺序的概率之和', 19))
    return svg('甲出现的次数与概率', 414, parts)


def joint_tables(d):
    parts = [label(330, 38, '行看首位，列看末位  ·  相同边缘下的两张表', 22, weight=650)]
    for left, name, matrix, color in [(18, '独立重采样', d['table'](d['first'][0]**2), '#2563eb'),
                                      (343, '保留上一位', d['joint'], '#0f766e')]:
        parts.append(label(left+150, 85, name, 22, color, 650))
        for i, row in enumerate(matrix):
            y = 140+70*i
            parts += [label(left+22, y+38, d['names'][i]), label(left+88+i*84, 125, d['names'][i]),
                      label(left+257, y+38, f'{sum(row):.2f}', 18, '#64748b'),
                      label(left+88+i*84, 311, f'{sum(r[i] for r in matrix):.2f}', 18, '#64748b')]
            for j, v in enumerate(row):
                x = left+49+84*j
                parts += [rect(x, y, 78, 62, color if i == j else '#e2e8f0'),
                          label(x+39, y+39, f'{v:.2f}', 21, 'white' if i == j else '#334155', 600)]
        parts.append(label(left+150, 365, f'重复率  {matrix[0][0]+matrix[1][1]:.0%}', 22, color, 650))
    return svg('对角格相加得到重复率', 397, parts)


def variance_split(d):
    parts = [label(330, 37, '看到首位，可以消除多少预测误差？', 23, weight=650)]
    start = 48
    for key, name, color in [('within', '组内', '#0f766e'), ('between', '组间', '#2563eb')]:
        width = 564*d[key]/d['var']
        parts += [rect(start, 68, width, 54, color),
                  label(start+width/2, 102, f"{name} {d[key]:.2f}", 20, 'white', 600)]
        start += width
    parts.append(label(330, 166, '向条件均值移动的比例与均方误差', 19))
    for t, risk in d['risks']:
        y = 190+42*t*4
        total = 398*risk/d['var']
        floor = 398*d['within']/d['var']
        parts += [label(60, y+20, f'{t:.0%}'), rect(113, y, total, 24, '#2563eb'),
                  rect(113, y, floor, 24, '#0f766e'), label(579, y+20, f'{risk:.5f}', 19)]
    return svg('分组预测降低组间误差', 412, parts)


def probability_bounds(d):
    from math import log10
    xy = lambda n, y: (87+2.89*(n-20), 114-43*log10(y))
    parts = [label(330, 36, '甲的比例至少为 75%  ·  概率按十倍刻度排列', 22, weight=650)]
    for i in range(7):
        y = xy(20, 10**-i)[1]
        parts += [segment((87, y), (607, y), '#cbd5e1', 1),
                  label(43, y+6, f'1e-{i}' if i else '1', 17)]
    for i, (name, color) in enumerate([('精确右尾', '#0f766e'), ('霍夫丁界', '#2563eb'),
                                       ('切尔诺夫界', '#b45309')], 1):
        x = 150+179*(i-1)
        parts += [point((x-65, 76), color), label(x, 83, name, 19, color)]
        pts = [xy(r[0], r[i]) for r in d['rows']]
        parts += [segment(a, b, color, 2, i == 2) for a, b in zip(pts, pts[1:])]
        parts += [f'<circle cx="{x}" cy="{y}" r="3.8" fill="{color}"/>' for x, y in pts]
    for n, *_ in d['rows']:
        parts.append(label(xy(n, 1)[0], 405, str(n), 18))
    parts.append(label(330, 443, '独立抽样次数  ·  连线只引导阅读', 19))
    return svg('二项右尾与两种指数界', 468, parts)


def probability_paths(title, rows, names, ymax, reference=None):
    xy = lambda x, y: (79+533*x/rows[-1][0], 353-232*y/ymax)
    parts = [label(330, 36, title, 23, weight=650)]
    for j in range(6):
        value = ymax*j/5
        y = xy(0, value)[1]
        parts += [segment((79, y), (612, y), '#cbd5e1', 1), label(45, y+6, f'{value:g}', 18)]
    if reference is not None:
        parts += [segment(xy(0, reference), xy(rows[-1][0], reference), '#b45309', 3, True),
                  label(523, 83, f'平稳值 {reference:g}', 19, '#b45309', 600)]
    for i, (name, color) in enumerate(zip(names, ['#2563eb', '#0f766e']), 1):
        x = 150+183*(i-1)
        parts += [point((x-65, 76), color), label(x, 83, name, 19, color, 600)]
        pts = [xy(r[0], r[i]) for r in rows]
        parts += [segment(a, b, color, 3, i == 1) for a, b in zip(pts, pts[1:])]
        parts += [point(pos, color) for pos in pts]
    parts += [label(xy(r[0], 0)[0], 389, str(r[0])) for r in rows]
    parts.append(label(330, 427, '步数', 19))
    return svg(title, 451, parts)


def prefix_forecast(d):
    return probability_paths(f"逐步揭开「{d['path']}」", d['trace'], ['已见甲数', '终点预测'], 5)


def mixing_paths(d):
    return probability_paths('从两个起点看第 t 步为甲的概率', d['rows'],
                             ['甲出发', '乙出发'], 1, float(d['pi'][0]))


def empirical_latency(d):
    xy = lambda t, prob: (88+(t-40)*6.4, 350-250*prob)
    parts = [label(330, 35, '十次请求里，有多少在阈值前返回？', 23, weight=650)]
    for v in [0, .25, .5, .75, .9, 1]:
        parts += [segment(xy(40, v), xy(124, v), '#e2e8f0'),
                  label(49, xy(40, v)[1]+5, f'{v:.0%}', 17)]
    prev = xy(40, 0)
    for t in d['ordered']:
        pos = xy(t, d['ecdf'](t))
        joint = (pos[0], prev[1])
        parts += [segment(prev, joint, '#2563eb', 4), segment(joint, pos, '#2563eb', 4)]
        prev = pos
    parts += [segment(prev, xy(124, 1), '#2563eb', 4),
              segment(xy(40, .95), xy(120, .95), '#b45309', 2, True),
              point(xy(d['quantile'](.95), .95), '#b45309'),
              label(380, 84, '95% · 第十条才达到', 20, '#b45309', 600)]
    for t in [40, 49, 70, 90, 120]:
        parts.append(label(xy(t, 0)[0], 380, t, 17))
    parts.append(label(330, 419, '横轴为毫秒 · 阶梯高度为累计比例', 19))
    return svg('首词元延迟的经验累积分布', 445, parts)


def smoothing_risk(d):
    y = lambda mse: 328-17400*mse
    parts = [label(330, 35, '固定二十次，哪种估计误差更小？', 23, weight=650),
             label(219, 76, '蓝 · 样本比例', 19, '#2563eb', 600),
             label(443, 76, '橙 · 加一平滑', 19, '#b45309', 600)]
    for v in [0, .004, .008, .012]:
        parts += [segment((88, y(v)), (624, y(v)), '#e2e8f0'),
                  label(46, y(v)+6, f'{v:.3f}', 17)]
    for i, (p, raw, smooth) in enumerate(d['risks']):
        x = 126+91*i
        parts += [segment((x, y(raw)), (x, y(smooth)), '#94a3b8', 3),
                  point((x, y(raw)), '#2563eb'), point((x, y(smooth)), '#b45309'),
                  label(x, 360, f'{p:g}', 18)]
    parts.append(label(330, 399, '横轴为假设真值 · 纵轴为均方误差', 19))
    return svg('不同真值下两种估计量的均方误差', 425, parts)


def test_rejection(d):
    n, p = d['n'], d['p0']
    parts = [label(330, 35, '拒绝域从哪一个计数开始？', 23, weight=650),
             label(191, 80, f"恰好 {d['observed']} 次 · {d['mass'](n, d['observed'], p):.2%}", 19, '#b45309', 600),
             label(467, 80, f"至少 {d['cut']} 次 · {d['size']:.2%}", 19, '#b91c1c', 600)]
    for prob in [0, .05, .10, .15]:
        y = 338-1270*prob
        parts += [segment((83, y), (627, y), '#e2e8f0'), label(45, y+6, f'{prob:.0%}', 17)]
    for j in range(6, n+1):
        x, height = 101+36*(j-6), 1270*d['mass'](n,j,p)
        color = '#b91c1c' if j >= d['cut'] else '#b45309' if j == d['observed'] else '#2563eb'
        parts += [rect(x-13, 338-height, 26, height, color), label(x, 367, j, 17, color)]
    parts.append(label(330, 409, '甲的次数 · 仅展示 6 至 20 次，概率未经重算', 18))
    return svg('旧规则下计数的右尾与检验门槛', 435, parts)


def beta_area(d):
    from math import comb
    a, b = d['a'], d['b']
    xy = lambda t, y: (67+552*t, 340-45*y)
    density = lambda t: (a+b-1)*comb(a+b-2, a-1)*t**(a-1)*(1-t)**(b-1)
    parts = [label(330, 36, f'十六次甲，四次乙 · Beta({a}, {b})', 23, weight=650)]
    for y in [0, 1, 2, 3, 4, 5]:
        parts += [segment(xy(0, y), xy(1, y), '#e2e8f0'), label(39, xy(0, y)[1]+6, y, 17)]
    for lo, hi, color in [(0, .6, '#ffedd5'), (.6, 1, '#99f6e4')]:
        pts = [xy(lo, 0)]
        for i in range(101):
            t = lo + (hi-lo)*i/100
            pts.append(xy(t, density(t)))
        pts.append(xy(hi, 0))
        coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)
        parts.append(f'<polygon points="{coords}" fill="{color}"/>')
    parts += [curve(xy, density, 0, 1, '#0f766e'),
              segment(xy(.6, 0), xy(.6, 5.5), '#b45309', 2, True),
              label(213, 171, '阈值 0.6 右侧的面积', 20),
              label(213, 211, f"{1-d['cdf'](.6):.2%}", 28, '#0f766e', 650)]
    for i in range(6):
        parts.append(label(xy(i/5, 0)[0], 370, f'{i/5:g}', 18))
    parts.append(label(330, 410, '横轴为甲的概率 · 纵轴为后验密度', 19))
    return svg('均匀先验下甲概率的后验密度与尾部面积', 438, parts)


def ordered_windows(d):
    xy = lambda i, v: (87+35*i, 339-25*(v-40))
    parts = [label(330, 35, '同样的十六个数，两种排列', 23, weight=650)]
    for v in [40, 42, 44, 46, 48, 50]:
        parts += [segment(xy(0, v), xy(15, v), '#e2e8f0'), label(47, xy(0, v)[1]+6, v, 17)]
    for values, color, name, x in [(sorted(d['series']), '#b45309', '按数值排序', 457),
                                    (d['series'], '#2563eb', '原始时间顺序', 210)]:
        parts.append(label(x, 73, name, 19, color, 600))
        for i, v in enumerate(values):
            if i:
                parts.append(segment(xy(i-1, values[i-1]), xy(i, v), color, 3))
            parts.append(point(xy(i, v), color))
    for i in range(len(d['series'])):
        parts.append(label(xy(i, 40)[0], 369, i+1, 17))
    parts.append(label(330, 409, '横轴为排列位置 · 纵轴为每分钟的中位延迟（毫秒）', 18))
    return svg('时间顺序与按数值排序的延迟对比', 437, parts)


def latency_fit(d):
    xy = lambda u, v: (78+58*(u-1), 359-2.55*(v-20))
    parts = [label(330, 35, '加入最后一条，直线转了多少？', 23, weight=650)]
    for v in [20, 40, 60, 80, 100, 120]:
        parts += [segment(xy(1, v), xy(10, v), '#e2e8f0'), label(43, xy(1, v)[1]+6, v, 17)]
    for x, name, a, b, color in [(185, '前九条', d['a9'], d['b9'], '#0f766e'),
                                  (452, '全部', d['a'], d['b'], '#2563eb')]:
        parts += [label(x, 75, f'{name} · 斜率 {b:.3f}', 19, color, 600),
                  segment(xy(1, a+b), xy(10, a+b*10), color, 3)]
    parts.append(segment(xy(10, d['a9']+10*d['b9']), xy(10, d['y'][-1]), '#b45309', 2, True))
    for u, v in zip(d['x'], d['y']):
        parts += [point(xy(u, v), '#b45309' if u == d['x'][-1] else '#334155'),
                  label(xy(u, 20)[0], 391, u, 18)]
    parts += [label(447, 153, f"留一残差 {d['diagnostics'][-1][1]:.2f} ms", 20, '#b45309', 600),
              label(330, 434, '横轴每单位为 100 个词元 · 纵轴为延迟（毫秒）', 18)]
    return svg('单个慢请求对拟合直线的影响', 460, parts)


def optimization_chart(title, axis, ticks, levels, series):
    """Each series supplies its own numeric abscissas, including irregular samples."""
    left, right, top, bottom = 82, 615, 106, 344
    x0, x1 = ticks[0][0], ticks[-1][0]
    y0, y1 = levels[0], levels[-1]

    def xy(x, y):
        return (round(left + (right-left)*(x-x0)/(x1-x0), 2),
                round(bottom - (bottom-top)*(y-y0)/(y1-y0), 2))

    parts = [label(330, 36, title, 23, weight=650)]
    for value in levels:
        parts += [segment(xy(x0, value), xy(x1, value), '#dbe3ed'),
                  label(41, xy(x0, value)[1]+6, f'{value:g}', 17)]
    for x, name in ticks:
        parts.append(label(xy(x, y0)[0], bottom+32, name, 17))
    for i, (name, pairs, style) in enumerate(series):
        color = ['#2563eb', '#b45309'][i]
        key = 330 if len(series) == 1 else 185+286*i
        parts += [segment((key-97, 70), (key-61, 70), color, 3, style == 'dash'),
                  label(key+25, 76, name, 19, color, 600)]
        coords = [xy(x, y) for x, y in pairs]
        if style != 'dots':
            for a, b in zip(coords, coords[1:]):
                parts.append(segment(a, b, color, 3, style == 'dash'))
        if style in ('dots', 'steps'):
            parts.extend(point(pos, color) for pos in coords)
    parts.append(label(330, 418, axis, 18))
    return svg(title, 443, parts)


def chord_gap(d):
    return optimization_chart('中点处，弦比函数高多少？', '横轴为插值比例 · 纵轴为损失',
        [(t, f'{t:g}') for t, _, _ in d['rows'][::2]], [0, 1.625, 3.25, 4.875, 6.5],
        [('函数值', [(i/80, d['section'](i/80)) for i in range(81)], 'line'),
         ('两端的弦', [(t, c) for t, _, c in d['rows']], 'dash')])


def descent_paths(d):
    from math import log10
    # A logarithmic ordinate keeps the crossing at small losses visible.
    return optimization_chart('第一步领先，八步后还领先吗？', '横轴为更新次数 · 纵轴为损失的常用对数',
        list(enumerate(range(9))), [-0.8, -0.4, 0, 0.4, 0.8, 1.2],
        [(name, [(k, log10(d['loss'](*z))) for k, z in enumerate(path)], 'steps')
         for name, path in zip(['步长 1/9', '步长 0.2'], d['tracks'])])


def damped_steps(d):
    return optimization_chart('减小阻尼时，两个方向各走多远？', '横轴按阻尼从大到小排列 · 纵轴为位移',
        [(i, f'{row[0]:g}') for i, row in enumerate(d['rows'])], [0, 0.5, 1, 1.5, 2],
        [(name, [(k, row[j]) for k, row in enumerate(d['rows'])], 'steps')
         for j, name in enumerate(['横向步', '纵向步'], 1)])


def feasible_path(d):
    return optimization_chart('把一份预算分给两个通道', '横轴为第一项权重 · 从右向左看投影后的损失',
        [(i/5, f'{i/5:g}') for i in range(6)], [1.8, 2.6, 3.4, 4.2, 5],
        [('线段上的损失', [(i/100, d['loss'](i/100, 1-i/100)) for i in range(101)], 'line'),
         ('投影后的点', [(x, d['loss'](x, y)) for x, y in d['path']], 'dots')])


def noise_limit(d):
    eta = d['rate']
    limit = eta/(2*(2-eta))
    return optimization_chart('平均超额风险为何不再趋向零？', '横轴为更新次数 · 每一点对全部抽样路径取平均',
        list(enumerate(range(9))), [0, 0.5, 1, 1.5, 2],
        [('平均超额风险', [(k, val) for k, _, val in d['rows']], 'steps'),
         ('极限 1/6', [(0, limit), (d['rows'][-1][0], limit)], 'dash')])


def saddle_cuts(d):
    return optimization_chart('同一个驻点，两条相反的截面', '横轴为截面参数 t · 纵轴为损失',
        [(t, f'{t:g}') for t, _, _ in d['rows'][::2]], [0, 2, 4, 6, 8, 10],
        [(name, [(row[0], row[j]) for row in d['rows']], 'steps')
         for j, name in enumerate(['同向 (t, t)', '反向 (t, −t)'], 1)])


def gradient_memory(d):
    return optimization_chart('一次梯度尖峰会被记住多久？', '横轴为更新次数 · 纵轴为乘在梯度前的系数',
        [(k, k) for k, _, _ in d['scales']], [0, 0.03, 0.06, 0.09, 0.12, 0.15],
        [(name, [(row[0], row[j]) for row in d['scales']], 'steps')
         for j, name in enumerate(['AdaGrad', 'RMSProp'], 1)])


def penalty_paths(d):
    return optimization_chart('第一项权重何时归零？', '横轴为惩罚系数 · 纵轴为横向参数的最优值',
        [(i, i) for i in range(10)], [0, 0.5, 1, 1.5, 2],
        [('L2 收缩', [(i/10, d['ridge'](i/10)[0]) for i in range(91)], 'line'),
         ('L1 软阈值', [(lam, b[0]) for lam, _, b in d['rows']], 'steps')])


def grid_scores(d):
    return optimization_chart('训练和验证会选中同一个系数吗？', '横轴为依次试验的惩罚系数 · 纵轴为平均损失',
        [(i, f'{lam:g}') for i, lam in enumerate(d['grid'])], [0, 0.5, 1, 1.5, 2],
        [(name, [(k, row[j]) for k, row in enumerate(d['rows'])], 'steps')
         for j, name in enumerate(['训练损失', '验证损失'], 2)])


def warm_cosine(d):
    return optimization_chart('从线性预热到余弦衰减', '横轴为实际更新编号 · 纵轴为本次使用的学习率',
        [(k, k) for k in range(1, len(d['rates'])+1)], [0, 0.05, 0.1, 0.15, 0.2],
        [('学习率', list(enumerate(d['rates'], 1)), 'steps')])


def entropy_rate(d):
    h, rate = d['h'], d['rate']
    y = lambda v: 275 - 186 * (v-rate) / (h-rate)
    parts = [label(330, 36, '序列变长，首位的额外开销逐渐摊薄', 23, weight=700),
             segment((36, 275), (624, 275), '#0f766e', 3, True),
             label(330, 358, f'熵率 {rate:.4f} bit / 词元', 20, '#0f766e', 600)]
    for j, n in enumerate(d['lengths']):
        v = rate + (h-rate)/n
        x = 70+104*j
        parts.extend([segment((x, 275), (x, y(v)), '#93c5fd', 5),
                      point((x, y(v)), '#2563eb'), label(x, y(v)-15, f'{v:.4f}', 18, '#1d4ed8'),
                      label(x, 310, f'{n} 位', 18)])
    return svg('每位平均熵与熵率', 384, parts)


def kl_directions(d):
    parts = [label(330, 34, '真实分布不动，只改变模型给甲的概率', 22, weight=700),
             label(65, 77, '模型给甲', 18), label(237, 77, '正向 KL / bit', 19, '#1d4ed8'),
             label(505, 77, '反向 KL / bit', 19, '#0f766e')]
    for j, (q, f, r) in enumerate(d['sweep']):
        y = 107+44*j
        parts.append(label(65, y+6, f'{q:.0%}'))
        for x, v, color in [(124, f, '#2563eb'), (390, r, '#0d9488')]:
            parts.append(rect(x, y-8, 147, 16, '#e2e8f0'))
            if v == float('inf'):
                parts.append(label(x+73, y+7, '∞', 26, '#b45309', 700))
            else:
                parts.extend([rect(x, y-8, v*84, 16, color), label(x+190, y+6, f'{v:.4f}', 18)])
    return svg('交换采样和计分分布', 365, parts)


def pmi_cells(d):
    parts = [label(330, 34, '实际共现与独立基准', 23, weight=700)]
    for j, (a, b, v) in enumerate(d['scores']):
        x, y = 172+316*(j%2), 56+133*(j//2)
        bg, fg = ('#dbeafe', '#1d4ed8') if v > 0 else ('#ffedd5', '#9a3412')
        parts.extend([rect(x-150, y, 300, 119, bg),
                      label(x, y+31, '甲乙'[j//2]+'甲乙'[j%2], 21, fg, 700),
                      label(x, y+64, f'实际 {a:.0%}　独立 {b:.0%}', 19),
                      label(x, y+98, f'贡献 {a*v:+.4f} bit', 20, fg, 600)])
    parts.append(label(330, 350, f"四格合计　{d['gain']:.6f} bit", 21, '#0f766e', 700))
    return svg('逐点互信息的加权贡献', 373, parts)


def token_mask(d):
    parts = [label(330, 36, '每个有效目标记一次损失', 23, weight=700)]
    for i, row in enumerate(d['batch']):
        y = 62+109*i
        parts.append(label(65, y+54, f'序列 {i+1}', 18))
        for j, token in enumerate(row):
            v = d['slots'][i*len(row)+j]
            x = 204+176*j
            bg, fg = {'甲': ('#dbeafe', '#1d4ed8'), '乙': ('#ccfbf1', '#0f766e'),
                      None: ('#e2e8f0', '#475569')}[token]
            parts.extend([rect(x-81, y, 162, 94, bg), label(x, y+36, token or '填充', 21, fg, 700),
                          label(x, y+72, f'{v:.4f}' if token else '跳过', 20, fg)])
    parts.append(label(330, 312, f"总损失 {d['running']:.4f} ÷ {d['valid']} 个目标 = {d['mean']:.4f} nat", 20, weight=600))
    return svg('跳过填充后的平均交叉熵', 344, parts)


def fisher_error(d):
    parts = [label(330, 36, '用起点的费舍尔信息近似 KL', 23, weight=700),
             label(70, 79, '概率步长', 18), label(321, 79, '二次近似的相对误差', 19, '#1d4ed8')]
    scale = 380/max(row[-1] for row in d['records'])
    for j, (step, _, _, error) in enumerate(d['records']):
        y = 111+45*j
        parts.extend([label(70, y+7, f'{step:.2f}'), rect(132, y-11, 380, 22, '#e2e8f0'),
                      rect(132, y-11, error*scale, 22, '#2563eb'),
                      label(583, y+7, f'{error:.2%}', 19, '#1d4ed8', 600)])
    parts.append(label(330, 349, f"起点 p = {d['p']:.2f}　单次信息 {d['info']:.4f}", 20, '#0f766e'))
    return svg('缩短步长对局部近似的影响', 375, parts)


def rounded_sums(d):
    unit = d['delta']
    return optimization_chart('加了十六次，哪些增量被保留下来？', '横轴为加法次数 · 纵轴为累计增量除以单次增量',
        [(k, k) for k in range(0, 17, 2)], [0, 4, 8, 12, 16],
        [(name, [(0, 0)]+[(row[0], (row[j]-1)/unit) for row in d['rows']], 'steps')
         for j, name in enumerate(['逐次舍入', '补偿累加'], 1)])


def sensitivity(d):
    from math import log2
    return optimization_chart('残差不变，解的误差为何成倍增加？', '横轴为行差指数 k · 纵轴为误差的二进制对数',
        [(k, k) for k, *_ in d['rows']], [-20, -16, -12, -8, -4, 0, 4],
        [(name, [(row[0], log2(row[j])) for row in d['rows']], 'steps')
         for j, name in enumerate(['原方程残差', '解的误差'], 2)])


def difference_sweep(d):
    from math import log10
    return optimization_chart('差分间距越小，导数越准吗？', '横轴 k 每增加 1，间距缩小十倍 · 纵轴为误差的常用对数',
        [(k, k) for k, *_ in d['rows'][::2]], [-10, -8, -6, -4, -2, 0, 2],
        [(name, [(row[0], log10(row[j])) for row in d['rows']], 'steps')
         for j, name in enumerate(['前向差分', '中心差分'], 1)])


def runge_curves(d):
    def xy(t, y):
        return round(352+266*t, 2), round(298-98*y, 2)

    parts = [label(330, 36, '同样十一处采样，端点附近发生了什么？', 23, weight=650)]
    for y in (-0.5, 0, 0.5, 1, 1.5, 2):
        parts += [segment(xy(-1, y), xy(1, y), '#cbd5e1'), label(46, xy(0, y)[1]+6, f'{y:g}', 17)]
    for t in (-1, -0.5, 0, 0.5, 1):
        parts.append(label(xy(t, 0)[0], 377, t, 18))
    for i, (kind, color) in enumerate([('等距', '#2563eb'), ('切比雪夫', '#b45309'), ('真值', '#0f766e')]):
        x = 135+200*i
        parts += [segment((x-70, 70), (x-37, 70), color, 3, i == 2),
                  label(x+23, 76, kind, 19, color, 600)]
        model = d['f']
        if i < 2:
            xs = d['nodes'](10, kind)
            model = d['interpolant'](xs, list(map(d['f'], xs)))
        coords = ' '.join(f'{a},{b}' for a, b in (xy(t, model(t)) for t in d['grid'][::5]))
        dash = ' stroke-dasharray="6 4"' if i == 2 else ''
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="3"{dash}/>')
    parts.extend(point(xy(t, d['f'](t)), '#2563eb') for t in d['nodes'](10, '等距'))
    parts.append(label(330, 416, '横轴为查询位置 · 蓝点是等距表中的真实读数', 18))
    return svg('等距与切比雪夫节点的十次插值', 443, parts)


def quadrature_errors(d):
    from math import log10
    return optimization_chart('同一张网格，两种面积估计', '横轴为小区间数，每次翻倍 · 纵轴为绝对误差的常用对数',
        [(i, row[0]) for i, row in enumerate(d['rows'])], [-14, -12, -10, -8, -6, -4, -2, 0],
        [(name, [(i, log10(row[j])) for i, row in enumerate(d['rows'])], 'steps')
         for j, name in enumerate(['梯形公式', '辛普森公式'], 1)])


def document_graph(d):
    weighted = 'weights' in d
    title = '路线上的数字是阅读成本' if weighted else '七条链接中，哪一条不能绕行？'
    coords = dict(zip(d['nodes'], [(86, 90), (86, 246), (241, 168),
                                   (419, 168), (574, 90), (574, 246)]))
    parts = [label(330, 36, title, 23, weight=700)]
    for e in d['edges']:
        u, v = e
        a, b = coords[u], coords[v]
        color = '#0f766e' if weighted and e in d['best'] else '#94a3b8'
        if not weighted and e in d['bridges']:
            color = '#c2410c'
        parts.append(segment(a, b, color, 6))
        if weighted:
            x, y = (a[0]+b[0])/2, (a[1]+b[1])/2
            parts.extend([rect(x-16, y-16, 32, 32, '#f8fafc'),
                          label(x, y+7, str(d['weights'][e]), 21, '#0f172a', 700)])
        elif e in d['bridges']:
            parts.append(label(330, 143, '桥', 20, color, 700))
    for i, (name, (x, y)) in enumerate(coords.items()):
        fill = '#1d4ed8' if i < 3 else '#0f766e'
        parts.extend([f'<circle cx="{x}" cy="{y}" r="25" fill="{fill}"/>',
                      label(x, y+8, name, 23, '#ffffff', 700)])
    caption = (f"绿色路线　{' → '.join(d['best'])}　成本 {d['dist']['F']}" if weighted else
               f"桥　{'、'.join(d['bridges'])}　　　　割点　{'、'.join(d['cuts'])}")
    parts.append(label(330, 319, caption, 20, weight=600))
    return svg(title, 350, parts)


def csr_diagram(d):
    parts = [label(330, 35, '从接收矩阵的一行找到连续的列下标', 22, weight=700)]
    i = d['nodes'].index('C')
    a, b = d['ptr'][i:i+2]
    for j, name in enumerate(d['nodes']):
        parts.append(label(92+46*j, 74, name, 17))
        parts.append(label(40, 106+34*j, name, 18, '#1d4ed8' if j == i else '#334155'))
        for k, value in enumerate(d['A'][j]):
            x, y = 92+46*k, 100+34*j
            fill = '#1d4ed8' if j == i and value else '#bfdbfe' if value else '#e2e8f0'
            parts.extend([rect(x-21, y-15, 42, 30, fill),
                          label(x, y+6, str(value), 17, '#ffffff' if j == i and value else '#334155')])
    parts.extend([label(491, 115, '接收者 C', 21, '#1d4ed8', 700),
                  label(491, 158, f'读取区间 [{a}, {b})', 20),
                  label(491, 198, '发送者　'+'、'.join(d['nodes'][j] for j in d['col'][a:b]), 19),
                  label(491, 240, ' + '.join(str(d['x'][j]) for j in d['col'][a:b])+f" = {d['dense'][i]}", 21, '#0f766e', 700)])
    for j, col in enumerate(d['col']):
        x = 57+42*j
        parts.extend([label(x, 323, str(j), 16, '#475569'),
                      rect(x-19, 333, 38, 38, '#1d4ed8' if a <= j < b else '#e2e8f0'),
                      label(x, 359, str(col), 19, '#ffffff' if a <= j < b else '#334155')])
    parts.append(label(330, 405, '上排为数组位置，下排为发送者下标', 18))
    return svg('CSR 行指针与列下标', 430, parts)


def fiedler_split(d):
    parts = [label(330, 36, '桥的两端更靠近分界线', 23, weight=700),
             segment((27, 179), (633, 179), '#64748b', 2, True)]
    for i, (name, v) in enumerate(zip(d['nodes'], d['modes'][1])):
        x = 80+i*100
        y = 179-207*v
        color = '#1d4ed8' if v > 0 else '#0f766e'
        parts.extend([rect(x-23, min(y, 179), 46, abs(y-179), color),
                      label(x, y-10 if v > 0 else y+25, f'{v:+.3f}', 18, color, 600),
                      label(x, 205 if v > 0 else 166, name, 20, color, 700)])
    parts.append(label(330, 344, f"第二特征值 {d['low']:.6f}　正负两侧各 {len(d['group'])} 篇", 20))
    return svg('Fiedler 向量的六个坐标', 371, parts)


def graph_messages(d):
    parts = [label(330, 36, 'A 的信号何时到达 F？', 23, weight=700)]
    for i, name in enumerate(d['nodes']):
        parts.append(label(130+90*i, 79, name, 20))
    for k, row in enumerate(d['history'][:4]):
        y = 116+56*k
        parts.append(label(47, y+6, f'层 {k}', 18))
        for i, v in enumerate(row):
            x = 130+90*i
            bg = '#1d4ed8' if v > 0.26 else '#93c5fd' if v > 0.08 else '#dbeafe' if v else '#e2e8f0'
            parts.extend([rect(x-42, y-24, 84, 48, bg),
                          label(x, y+7, f'{v:.3f}' if v else '0', 18, '#ffffff' if v > 0.26 else '#1e293b')])
    parts.append(label(330, 350, f"第三层 F 首次收到信号　{d['history'][3][5]:.6f}", 20, '#1d4ed8', 600))
    return svg('四层节点状态', 379, parts)


def group_selection(d):
    parts = [label(330, 35, f"相同的 {d['total']} 张图，换两种分组规则", 22, weight=700),
             label(82, 81, '至少几条', 18), label(266, 81, '事先指定', 19, '#1d4ed8', 700),
             label(505, 81, '事后择优', 19, '#0f766e', 700)]
    for j, k in enumerate(range(1, len(d['inside'])+1)):
        y = 115+42*j
        parts.append(label(82, y+6, str(k)))
        for x, hist, color in [(157, d['fixed'], '#1d4ed8'), (397, d['chosen'], '#0f766e')]:
            count = d['tail'](hist, k)
            parts.extend([rect(x, y-8, 127, 16, '#e2e8f0'),
                          rect(x, y-8, 127*count/d['total'], 16, color),
                          label(x+170, y+6, str(count), 18, color, 600)])
    parts.append(label(330, 383, '横条为满足条件的比例，数字为图的张数', 18))
    return svg('固定分组与择优分组的对照', 411, parts)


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
                              ('eigenvalues', '特征值与特征向量', eigendirections),
                              ('svd', '奇异值分解', singular_axes),
                              ('pca', '主成分分析', principal_axes),
                              ('linear-transformations', '线性变换', coordinates),
                              ('orthogonality', '正交与标准正交', orthogonal_split),
                              ('matrix-norms', '矩阵范数', directional_gain),
                              ('positive-definite', '正定矩阵', definiteness),
                              ('matrix-decompositions', '矩阵分解', elimination),
                              ('limits-and-continuity', '极限与连续性', temperature_curves),
                              ('derivatives', '导数与微分', loss_tangent),
                              ('integration', '积分', integral_bounds),
                              ('series-and-sequences', '级数与数列', series_error),
                              ('partial-derivatives', '偏导数与梯度', gradient_steps),
                              ('jacobian-and-hessian', '雅可比矩阵与海森矩阵', derivative_tables),
                              ('backpropagation', '链式法则与反向传播', backward_branches),
                              ('optimality-conditions', '最优性条件', value_bound),
                              ('automatic-differentiation', '自动微分', ad_modes),
                              ('random-variables', '随机变量入门', count_steps),
                              ('common-distributions', '常见分布', binomial_bars),
                              ('joint-distributions', '联合分布', joint_tables),
                              ('expectation-and-moments', '期望与矩', variance_split),
                              ('concentration-inequalities', '集中不等式', probability_bounds),
                              ('stochastic-processes', '随机过程', prefix_forecast),
                              ('markov-chains', '马尔可夫链', mixing_paths),
                              ('descriptive-statistics', '描述统计', empirical_latency),
                              ('estimation-theory', '估计理论', smoothing_risk),
                              ('hypothesis-testing', '假设检验', test_rejection),
                              ('bayesian-inference', '贝叶斯推断', beta_area),
                              ('time-series', '时间序列', ordered_windows),
                              ('regression-analysis', '回归分析', latency_fit),
                              ('convex-optimization', '凸优化', chord_gap),
                              ('gradient-descent', '梯度下降', descent_paths),
                              ('second-order-methods', '二阶方法', damped_steps),
                              ('constrained-optimization', '约束优化', feasible_path),
                              ('stochastic-optimization', '随机优化', noise_limit),
                              ('optimization-landscape', '优化景观', saddle_cuts),
                              ('adaptive-learning-rates', '自适应学习率', gradient_memory),
                              ('regularization', '正则化方法', penalty_paths),
                              ('hyperparameter-optimization', '超参数优化', grid_scores),
                              ('learning-rate-schedules', '学习率调度', warm_cosine),
                              ('entropy', '熵', entropy_rate),
                              ('kl-divergence', 'KL 散度', kl_directions),
                              ('mutual-information', '互信息', pmi_cells),
                              ('cross-entropy', '交叉熵', token_mask),
                              ('fisher-information', '费舍尔信息', fisher_error),
                              ('floating-point-arithmetic', '浮点运算', rounded_sums),
                              ('numerical-linear-algebra', '数值线性代数', sensitivity),
                              ('numerical-optimization', '数值优化', difference_sweep),
                              ('interpolation-and-approximation', '插值与逼近', runge_curves),
                              ('numerical-integration', '数值积分', quadrature_errors),
                              ('graph-basics', '图的基本概念', document_graph),
                              ('graph-representations', '图的表示', csr_diagram),
                              ('graph-algorithms', '图算法', document_graph),
                              ('spectral-graph-theory', '谱图理论', fiedler_split),
                              ('graph-neural-networks', '图神经网络', graph_messages),
                              ('random-graphs', '随机图', group_selection),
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
