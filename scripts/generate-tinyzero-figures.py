"""从真实棋谱、搜索和训练记录绘制正文配图。先运行 package-tinyzero.py。"""

import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
import re
from statistics import mean
import sys
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'docs/public/tinyzero'
sys.path.insert(0, str(PUBLIC))
sys.dont_write_bytecode = True
from tinyzero_diagrams import draw as draw_diagrams
from tinyzero import Board, format_move, RulePlayer, parse_move
from tinyzero.match import PUZZLE, RACE
from tinyzero.human_data import GAMES
from tinyzero.search import best, rollout, search, visits
from tinyzero.network import encode, initialize
from tinyzero.portable import read_model, portable_predict

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
generated = set()
DARK, GREY, TEAL, BLUE, ORANGE = '#1e293b', '#64748b', '#0f766e', '#2563eb', '#b45309'


def text(x, y, label, size=17, color=DARK, bold=False, align="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" fill="{color}" '
            f'font-weight="{650 if bold else 450}">{escape(str(label))}</text>')


def box(x, y, w, h, color, r=6):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'


def write(name, title, h, shapes, width=660, header=True):
    svg = '\n'.join(['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
                     'font-family="Inter,PingFang SC,Microsoft YaHei,sans-serif" role="img">' % (width, h),
                     f'<title>{escape(title)}</title>', box(0, 0, width, h, '#f8fafc'),
                     *([text(width//2, 32, title, 20, bold=True)] if header else []), *shapes, '</svg>', ''])
    path = PUBLIC / 'figures' / (name + '.svg')
    if path.name in generated:
        raise SystemExit(f'配图重名：{path.name}')
    generated.add(path.name)
    if args.check:
        if not path.is_file() or path.read_text('utf8') != svg:
            raise SystemExit(f'{name} 需要重绘')
    else:
        path.parent.mkdir(exist_ok=True)
        path.write_text(svg, 'utf8')


def boards(name, title, examples):
    shapes = []
    for j, (label, board, highlights) in enumerate(examples):
        x, y = 64 + 328 * j, 106
        shapes.append(text(x + 108, 65, label, 17, TEAL, True))
        shapes.append(box(x - 15, y - 15, 246, 246, '#f6e2bf'))
        for i in range(9):
            shapes.extend([text(x + 27*i, y - 21, 'ABCDEFGHI'[i], 13, GREY),
                           text(x - 24, y + 27*i + 5, i + 1, 13, GREY),
                           box(x, y + i*27, 216, 1, '#b79b70', 0), box(x + i*27, y, 1, 216, '#b79b70', 0)])
        for i, m in enumerate(board.moves):
            color = DARK if i % 2 == 0 else 'white'
            shapes.append(f'<circle cx="{x+m%9*27}" cy="{y+m//9*27}" r="10" fill="{color}" stroke="{GREY}"/>')
        for m in highlights:
            shapes.append(f'<circle cx="{x+m%9*27}" cy="{y+m//9*27}" r="12" stroke="#b91c1c" stroke-width="3" fill="none"/>')
    write(name, title, 355, shapes)


def bars(name, title, rows, cap):
    shapes = []
    for i, (label, score, value) in enumerate(rows):
        y = 62 + 42 * i
        shapes.extend([text(128, y + 7, label, 16, DARK, True, 'end'),
                       box(146, y - 10, 318, 20, '#e2e8f0'),
                       box(146, y - 10, round(score/cap*318, 2), 20, [TEAL, BLUE, ORANGE][i % 3]),
                       text(477, y + 6, value, 16, DARK, False, 'start')])
    write(name, title, 59 + len(rows)*42, shapes)


def flow(name, title, rows):
    shapes = []
    for i, items in enumerate(rows):
        y = 56 + i*96
        for j, (label, value) in enumerate(items):
            x, color = 20 + 218*j, [BLUE, TEAL, ORANGE][j]
            shapes.extend([box(x, y, 184, 74, 'white'), box(x, y, 184, 4, color, 2),
                           text(x+92, y+32, label, 17, color, True), text(x+92, y+58, value, 16)])
            if j < 2:
                shapes.append(text(x+201, y+44, '→', 22, GREY))
    write(name, title, 56 + len(rows)*96, shapes)


root = Board.from_record(PUZZLE)
loss = Board.from_record(PUZZLE + ' D4 F5')
boards('board', '从最后一手向两侧找同色棋子', [
    ('落子前 · 白方可胜点', root, root.winning_moves(-1)),
    ('落子后 · 白棋连线', loss, loss.winning_line)])
boards('players', '红圈是轮到黑棋时规则玩家的选择', [
    (label, b, [RulePlayer(42).choose(b)])
    for label, b in [('防守题', root), ('进攻题', Board.from_record(RACE))]])
rows = []
for m in ('D4', 'F5'):
    counts = Counter(rollout(Board.from_record(PUZZLE + ' ' + m), Random(i)) for i in range(64))
    rows.append((m, counts[1], f'黑胜 {counts[1]} / 64'))
bars('rollout', '从第九手开始随机续弈 · 黑棋获胜局数', rows, 64)
trace = []
search(root, 74, trace=trace)
(a, b), leaf, _ = trace[-1]
flow('mcts', '第 74 次模拟 · 从叶子往根回传', [[
    (format_move(b) + ' 后 · 黑', f'{int(leaf):+d}'),
    (format_move(a) + ' 后 · 白', f'{int(-leaf):+d}'), ('根局面 · 黑', f'{int(leaf):+d}')]])
shapes = []
for i, (label, board) in enumerate([('黑走前', root), ('白走前', Board.from_record(PUZZLE + ' F5'))]):
    planes = encode(board)
    for side in range(2):
        y = 92 + i*98 + side*40
        shapes.append(text(88, y+6, label + (' · 己方' if not side else ' · 对方'), 16))
        for j, v in enumerate(planes[side, 4].tolist()):
            x = 168 + j*53
            if not side and not i:
                shapes.append(text(x+24, 64, 'ABCDEFGHI'[j] + '5', 14, GREY))
            shapes.extend([box(x, y-16, 48, 32, [TEAL, BLUE][side] if v else '#e2e8f0'),
                           text(x+24, y+6, int(v), 16, 'white' if v else GREY)])
write('encoding', '同一个第五行 · 绿色是己方，蓝色是对方', 264, shapes)
model = initialize()
flow('two-heads', '两条路径共用同一份局面表示', [
    [('棋盘', f'{model.shared.in_features} 个输入'), ('共享层', f'{model.shared.out_features} 个特征'),
     ('策略头', f'{model.policy.out_features} 个分数')],
    [('同一棋盘', '按行动方编码'), ('同一共享层', '复用上面的特征'), ('价值头', '胜负期望')]])
p, _ = model.predict(root)
tree = search(root, 128, model.predict)
ids = sorted({41, best(p), best(visits(tree))})
bars('puct', '同一棵树的三个候选点 · 访问次数', [
    (format_move(m), tree.children[m].n, f'{tree.children[m].n} 次') for m in ids], max(n.n for n in tree.children.values()))
data = json.loads((PUBLIC / 'models/history.json').read_text())
rounds = data['training']['7']
game = Board.from_record(rounds[0][0][0])
flow('self-play', '同一盘棋，最后两个样本各看自己的结果', [
    [('第 %d 手前' % (len(game.moves)+i+1), '黑走' if i == -2 else '白走'),
     ('实际落点', format_move(game.moves[i])), ('价值标签', f'{game.result * side:+d}')]
    for i, side in ((-2, 1), (-1, -1))])
flow('training', '种子 7 · 两轮数据怎样进入样本池', [
    [(f'第 {n} 轮', f'{len(records)} 盘'), ('新增', f'{sum(len(r.split()) for r in records)} 条'),
     ('池中保留', f'{size} 条')] for n, (records, size, *_) in enumerate(rounds, 1)])
params = read_model((PUBLIC / 'models/trained.json').read_text())
move = best(portable_predict(params, root)[0])
bad = Board.from_record(PUZZLE + ' ' + format_move(move))
boards('diagnosis', '训练后 · 黑棋漏防的两手', [
    ('网络执黑 · ' + format_move(move), bad, [move]),
    ('规则执白 · 回应', Board.from_record(bad.record()+' F5'), [41])])
rows = []
for who, title in [('old', '初始'), ('rule', '规则')]:
    for seed in (7, 17, 27):
        score = mean((game['score']+1)/2 for game in data['evaluation'][f'{seed}-{who}'])
        rows.append((f'{title} · {seed}', score, f'{score:.2%}'))
bars('arena', '新模型的对局得分率 · 每行交换先后手共八局', rows, 1)
b = Board.from_record(PUZZLE + ' D4')
p, v = portable_predict(params, b)
flow('export', '把训练后的权重带到网页棋盘', [[('PyTorch', '参数转成列表'), ('JSON', '只保存数值和格式'),
    ('浏览器 · 白走', f'{format_move(best(p))}   价值 {v:.4f}')]])
final = Board.from_record(GAMES[0][1])
prior = Board.from_record(final.record())
played = prior.undo()
boards('human-games', '真人棋谱 001 · 预测落点和找胜点是两道题', [
    (f'第 {len(final.moves)} 手前 · 黑方胜点', prior, prior.winning_moves(prior.turn)),
    ('实战 · 黑棋走 ' + format_move(played), final, final.winning_line)])


def comparison(slug, title, rows):
    """负数从同一零线向左，图例只写实验实际输出的量。"""
    shapes = []
    peak = max(abs(x) for _, x in rows) or 1
    signed = any(x < 0 for _, x in rows)
    # 正确率、得分率统一画到 1，避免把 5% 误读为满分。其余图标出各自的刻度。
    if title.endswith(('正确率', '得分率')):
        peak = 1
    zero, width = (339, 161) if signed else (160, 344)
    bottom = 48+37*len(rows)
    left = zero-width if signed else zero
    shapes.append(box(left, bottom, zero+width-left, 1, '#94a3b8', 0))
    for fraction in ((-1, 0, 1) if signed else (0, 0.5, 1)):
        pos = zero+fraction*width
        tick = f'{fraction*peak:.5f}'.rstrip('0').rstrip('.')
        shapes.extend([box(pos-0.5, bottom, 1, 5, GREY, 0), text(pos, bottom+22, tick, 14, GREY)])
    shapes.append(box(zero-1, 48, 2, 37*len(rows), GREY, 0))
    for i, (label, value) in enumerate(rows):
        y = 66+37*i
        size = abs(value)/peak*width
        color = ORANGE if value < 0 else (TEAL if i % 2 else BLUE)
        number = str(value) if isinstance(value, int) else f'{value:.5f}'.rstrip('0').rstrip('.')
        shapes += [text(141, y+5, label, 16, DARK, True, 'end'),
                   box(zero if value >= 0 else zero-size, y-8, size, 16, color, 3),
                   text(532, y+5, number, 16, DARK, False, 'start')]
    write(slug, title, bottom+35, shapes)


def curves(slug, title, data):
    shapes = []
    for i, (name, color) in enumerate(zip(data, (BLUE, ORANGE))):
        shapes.append(text(254+i*145, 61, name, 16, color, True))
    for k, label in enumerate(('真人落点命中率', '自弈训练损失', '战术题正确率', '对固定基准的得分率')):
        x, y = 65+316*(k % 2), 114+197*(k//2)
        peak = max(row[k] or 0 for path in data.values() for row in path) or 1
        peak = (int(peak*10)+1)/10
        shapes.append(text(x+108, y-24, label, 16, DARK, True))
        for v in (0, 0.5, 1):
            ypos = y+112*(1-v)
            shapes.extend([box(x, ypos, 234, 1, '#cbd5e1', 0),
                           text(x-7, ypos+4, f'{peak*v:.2f}', 13, GREY, False, 'end')])
        for j in range(len(next(iter(data.values())))):
            shapes.append(text(x+58*j, y+139, f'{j} 轮', 13, GREY))
        for path, color in zip(data.values(), (BLUE, ORANGE)):
            points = [(x+j*58, y+112*(1-row[k]/peak)) for j, row in enumerate(path) if row[k] is not None]
            coords = ' '.join(f'{a},{b}' for a, b in points)
            shapes.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.5"/>')
            for a, b in points:
                shapes.append(f'<circle cx="{a}" cy="{b}" r="3.6" fill="{color}"/>')
    write(slug, title, 481, shapes)


def matrix(slug, title, rows):
    shapes = []
    for i, label in enumerate(('初始', '一轮', '两轮', '规则')):
        shapes.extend([text(231+i*108, 69, label, 16, BLUE, True),
                       text(118, 107+i*52, label, 16, TEAL, True)])
        for j, rate in enumerate(rows[i]):
            color = '#e2e8f0' if i == j else '#ccfbf1' if rate > .5 else '#ffedd5' if rate < .5 else 'white'
            shapes.extend([box(179+j*108, 79+i*52, 104, 48, color, 5),
                           text(231+j*108, 108+i*52, '—' if i == j else f'{rate:.1%}', 17)])
    write(slug, title, 304, shapes)


for slug, (title, values) in json.loads((ROOT/'scripts/data/tinyzero-advanced.json').read_text()).items():
    draw = {'league': matrix, 'beyond-imitation': curves}.get(slug, comparison)
    draw(slug, title, values)


draw_diagrams(write)


def check_references():
    """VitePress 可能会内联小图，正文链接仍须能单独打开同一份原图。"""
    source = ROOT / 'docs/tinyzero'
    referenced = set()
    image = re.compile(r'!\[([^\]]*)\]\((/tinyzero/figures/([^/)]+\.svg))\)')
    for page in source.glob('*.md'):
        body = page.read_text('utf8')
        for match in image.finditer(body):
            alt, url, filename = match.groups()
            if filename not in generated:
                raise SystemExit(f'{page.name} 引用了未生成的图：{filename}')
            if not alt.strip() or f'[{match.group()}]({url})' not in body:
                raise SystemExit(f'{page.name} 请为 {filename} 补齐替代文字及原图链接')
            referenced.add(filename)
    if missing := generated - referenced:
        raise SystemExit(f'正文未引用这些图：{sorted(missing)}')
    print(f'已核对 {len(referenced)} 张 TinyZero 配图和正文引用')


if args.check:
    check_references()
