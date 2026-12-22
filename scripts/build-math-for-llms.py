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
