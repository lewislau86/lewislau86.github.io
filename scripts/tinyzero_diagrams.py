"""TinyZero 原理图。由 generate-tinyzero-figures.py 调用，复用课程裁判与实验输出。"""

from pathlib import Path
import json
import math
import re
from xml.sax.saxutils import escape

import torch
from tinyzero import Board, format_move, parse_move
from tinyzero.board import DIRECTIONS
from tinyzero.match import PUZZLE, RACE
from tinyzero.human_data import FIRST_SGF, GAMES
from tinyzero.network import initialize
from tinyzero.review import turning_point, B7, F5, H6
from tinyzero.search import best, search, select, visits
from tinyzero.tactics import puzzles, remap, transform

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / 'docs/public/tinyzero'
INK, MUTED, GRID = '#172b42', '#475e74', '#cbd5e1'
BLUE, TEAL, AMBER = '#2159bd', '#0f766e', '#a44a09'
PALE = {TEAL: '#d5f4eb', BLUE: '#e3edff', AMBER: '#ffedd5',
        INK: '#e2e8f0', MUTED: '#e9eff5'}
COLORS = (BLUE, TEAL, AMBER)


def output(name, pattern):
    """只读执行后的标准输出，格式改变时让重绘失败。"""
    book = json.loads((BOOK / 'notebooks' / f'{name}.ipynb').read_text('utf8'))
    log = ''.join(''.join(o['text']) for cell in book['cells']
                  for o in cell.get('outputs', []) if o.get('name') == 'stdout')
    rows = re.findall(pattern, log, re.M)
    if not rows:
        raise ValueError(f'{name} 的 Notebook 中找不到 {pattern}')
    return rows


class Diagram:
    """600 单位画布。标题下分隔线，末行留给读图提示或计量单位。"""

    def __init__(self, title):
        self.title = title
        self.items = []
        self.rect(22, 21, 5, 23, TEAL, 2)
        self.label(40, 33, title, 22, INK, 'start', True)
        self.line(22, 60, 578, 60, GRID, 1)

    def label(self, x, y, value, size=18, color=INK, align='middle', bold=False):
        self.items.append(f'<text x="{x:g}" y="{y+size*.35:g}" font-size="{size}" '
                          f'text-anchor="{align}" font-weight="{650 if bold else 450}" '
                          f'fill="{color}">{escape(str(value))}</text>')

    def rect(self, x, y, w, h, fill, r=6):
        self.items.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
                          f'rx="{r}" fill="{fill}"/>')

    def dot(self, x, y, r, color, stroke='none', width=1):
        self.items.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{color}" '
                          f'stroke="{stroke}" stroke-width="{width}"/>')

    def line(self, x, y, u, v, color=MUTED, width=2, dash=False):
        pattern = ' stroke-dasharray="5 5"' if dash else ''
        self.items.append(f'<path d="M{x:g} {y:g} L{u:g} {v:g}" stroke="{color}" '
                          f'stroke-width="{width}" stroke-linecap="round"{pattern}/>')

    def arrow(self, x, y, u, v, color=MUTED, dash=False):
        angle = math.atan2(v-y, u-x)
        self.line(x, y, u, v, color, 2.5, dash)
        for da in (0.55, -0.55):
            self.line(u, v, u-9*math.cos(angle+da), v-9*math.sin(angle+da), color, 2.5)

    def node(self, x, y, w, title, sub='', color=BLUE):
        h = 68 if sub else 44
        self.rect(x-w/2, y-h/2, w, h, PALE[color], 9)
        self.label(x, y-13 if sub else y, title, 19, color, bold=True)
        if sub:
            self.label(x, y+14, sub, 17)

    def save(self, emit, name, y, note):
        self.line(22, y, 578, y, GRID, 1)
        self.label(300, y+26, note, 17, MUTED)
        emit(name, self.title, y+52, self.items, width=600, header=False)

    def board(self, b, x, y, s=26, *, marks=None, lines=(), numbers=None, size=9,
              axes=True, crop=False):
        """棋子按落子顺序着色。marks 为待选点，lines 只连接已核对的直线。"""
        end = s*(size-1)
        self.rect(x-s*.57, y-s*.57, end+s*1.14, end+s*1.14, '#f7e4c0')
        if crop:
            self.rect(x+2.5*s, y+2.5*s, 9*s, 9*s, '#c8ede2', 0)
        for i in range(size):
            self.line(x+i*s, y, x+i*s, y+end, '#b39871', 1)
            self.line(x, y+i*s, x+end, y+i*s, '#b39871', 1)
            if axes:
                self.label(x+i*s, y-s*.57-13, 'ABCDEFGHI'[i], 15, MUTED)
                self.label(x-s*.57-14, y+i*s, i+1, 15, MUTED)

        def xy(m):
            offset = 3 if crop else 0
            return x+(m % 9+offset)*s, y+(m//9+offset)*s

        for moves, color in lines:
            a, z = min(moves), max(moves)
            self.line(*xy(a), *xy(z), color, 6)
        for i, m in enumerate(b.moves):
            cx, cy = xy(m)
            self.dot(cx, cy, s*.385, 'white' if i % 2 else INK, '#596068')
            if numbers:
                self.label(cx, cy, i+1, 15, INK if i % 2 else 'white', bold=True)
        for m, (label, color) in (marks or {}).items():
            assert m in b.legal_moves()
            cx, cy = xy(m)
            self.dot(cx, cy, s*.46, color, 'white', 1.5)
            self.label(cx, cy, label, max(12, int(s*.49)), 'white', bold=True)


def prefix(record, n):
    return Board.from_record(' '.join(record.split()[:n]))


def winning_line(board, action):
    played = Board.from_record(board.record())
    played.play(action)
    assert played.winning_line
    return played.winning_line


def twin(emit, slug, title, examples, note):
    d = Diagram(title)
    for x, (label, b, marks, lines) in zip((156, 444), examples):
        d.label(x, 85, label, 19, INK, bold=True)
        d.board(b, x-100, 146, 25, marks=marks, lines=lines)
    d.save(emit, slug, 380, note)


def strip(d, x, y, width, values, colors):
    for n, color in zip(values, colors):
        w = n/sum(values)*width
        d.rect(x, y-12, w, 24, color, 0)
        x += w


def overview(emit):
    d = Diagram('从下一手到下一代棋手')
    for x, y, label, sub, color in [
        (114, 126, '当前网络', '给落点和局面打分', BLUE),
        (300, 126, '树搜索', '试走，统计票数', BLUE),
        (486, 126, '自我对弈', '抽一手，继续下', BLUE),
        (486, 282, '样本池', '局面、票数、胜负', TEAL),
        (300, 282, '批量训练', '算梯度，更新权重', TEAL),
        (114, 282, '新版网络', '保存参数', TEAL),
    ]:
        d.node(x, y, 162, label, sub, color)
    for x in (197,383):
        d.arrow(x, 126, x+19, 126, BLUE)
        d.arrow(x+19, 282, x, 282, TEAL)
    d.arrow(486, 166, 486, 241, TEAL)
    d.label(464, 203, '终局后', 17, TEAL, 'end')
    d.arrow(114, 241, 114, 166, TEAL)
    d.label(136, 203, '下一轮', 17, TEAL, 'start')
    d.arrow(114, 320, 114, 368, AMBER, True)
    d.node(114, 398, 162, '换色对赛', color=AMBER)
    d.label(220, 398, '冻结对手和开局，单独检验棋力', 18, AMBER, 'start')
    d.save(emit, 'learning-loop', 448, '蓝色阶段权重固定。参数在绿色阶段更新，比赛成绩另记。')


def opening(emit, root):
    d = Diagram('第九手之前，黑白各走了四步')
    d.board(root, 58, 116, 33, numbers=True)
    d.label(462, 103, '棋谱顺序', 20, INK, bold=True)
    for i, m in enumerate(root.moves):
        x, y = 401+111*(i % 2), 151+57*(i//2)
        d.dot(x-19, y, 15, 'white' if i % 2 else INK, MUTED)
        d.label(x-19, y, i+1, 16, INK if i % 2 else 'white', bold=True)
        d.label(x+21, y, format_move(m), 20, INK, bold=True)
    d.label(458, 374, '下一手轮到黑棋', 18, TEAL, bold=True)
    d.save(emit, 'opening', 415, '按数字依次摆子，找出第五行还空着的交叉点。')

    d = Diagram('F5 怎样变成动作编号？')
    for i in range(9):
        x = 114+52*i
        d.label(x, 94, format_move(36+i), 19, TEAL if 36+i == F5 else INK, bold=True)
        coord = parse_move('ABCDEFGHI'[i]+'5')
        d.rect(x-23, 118, 46, 43, TEAL if coord == F5 else '#e2e8f0')
        d.label(x, 139, coord, 19, 'white' if coord == F5 else INK, bold=True)
    d.label(48, 94, '坐标', 17, MUTED)
    d.label(48, 139, '编号', 17, MUTED)
    d.arrow(114, 179, 374, 179, TEAL)
    d.label(244, 204, '从 A5 向右走 5 格', 17, TEAL)
    r, c = divmod(F5, 9)
    d.save(emit, 'action-index', 231, f'跳过 {r} 行，再向右移 {c} 格。编号为 {r} × 9 + {c} = {F5}。')

    d = Diagram('只查经过最后一手的四条线')
    for i, ((dr, dc), name) in enumerate(zip(DIRECTIONS, ('横向', '纵向', '主斜线', '副斜线'))):
        x, y = 84+i*144, 155
        d.rect(x-63, y-63, 126, 126, '#f7e4c0')
        for k in range(-2, 3):
            d.line(x-50, y+25*k, x+50, y+25*k, '#b39871', 1)
            d.line(x+25*k, y-50, x+25*k, y+50, '#b39871', 1)
        for k in (-1, 1):
            d.arrow(x, y, x+50*k*dc, y+50*k*dr, TEAL)
        d.dot(x, y, 10, INK)
        d.label(x, 246, name, 18, bold=True)
    d.save(emit, 'line-scan', 275, '每次沿一条线数两侧的同色子，中心这颗只算一次。')

    d = Diagram('有两张清单时，先查哪一张？')
    for i, (test, action, detail) in enumerate([
        ('我方有胜点？', '直接取胜', '进攻题选 E1'),
        ('对手有胜点？', '占住胜点', '防守题选 F5'),
        ('两张清单都空', '随机抽签', '只从空位中选')]):
        y = 112+110*i
        d.node(150, y, 238, test, color=BLUE)
        d.arrow(272, y, 344, y, TEAL)
        if i < 2:
            d.label(308, y-17, '有', 16, TEAL)
            d.arrow(150, y+25, 150, y+82)
            d.label(174, y+54, '无', 16, MUTED)
        d.node(460, y, 220, action, detail, TEAL)
    assert Board.from_record(RACE).winning_moves(1) == [parse_move('E1')]
    assert root.winning_moves(-1) == [F5]
    d.save(emit, 'rule-choice', 386, '一旦向右找到走法就返回，只有向下才检查下一项。')


def search_basics(emit, root, net, history, rows):
    d = Diagram('沿棋谱收奖励，沿反方向算回报')
    end = Board.from_record(PUZZLE+' D4 F5')
    for i, (label, sub) in enumerate([('黑棋行棋前', '已下 8 手'), ('白棋行棋前', '已下 9 手'),
                                         ('白棋胜', '终局')]):
        d.node(95+205*i, 121, 140, label, sub, COLORS[i])
    for x, label in ((170, 'D4'), (375, 'F5')):
        d.arrow(x, 121, x+54, 121)
        d.label(x+27, 99, label, 17)
    for i, gamma in enumerate((1., .9)):
        y = 205+i*70
        d.label(505, y, f'γ = {gamma:.1f}', 18, MUTED)
        d.label(300, y, f'G₉ = {end.result}', 19, TEAL, bold=True)
        d.arrow(245, y, 158, y, TEAL)
        d.label(201, y-17, '× γ', 16, TEAL)
        d.label(95, y, f'G₈ = {gamma*end.result:g}', 19, BLUE, bold=True)
    d.save(emit, 'return-path', 310, '全程从黑方看。D4 即时得 0，白方 F5 让黑方得 −1。')

    d = Diagram('树往下试走，分数往上回传')
    for i, (board, name) in enumerate([(root, '第八手后'), (prefix(end.record(), 9), '黑下 D4'), (end, '白下 F5')]):
        y = 109+i*111
        if i:
            d.arrow(178, y-74, 178, y-39, BLUE)
            d.arrow(481, y-26, 481, y-82, TEAL)
            d.label(525, y-55, '取反', 17, TEAL)
        d.node(178, y, 234, name, ('黑' if board.turn==1 else '白')+'方视角')
        d.line(300, y, 400, y, GRID, 2, True)
        d.node(481, y, 144, f'{board.turn*end.result:+d}', color=TEAL)
    d.arrow(135, 146, 53, 206, MUTED, True)
    d.label(46, 230, 'F5', 17, MUTED)
    d.save(emit, 'tree-path', 390, '实线只跟踪 D4 这条路径，旁支 F5 不参与本次回传。')

    d = Diagram('掩码放在 softmax 之前')
    raw = torch.tensor([0., 100., 0.])
    for i, (label, mid) in enumerate([('改成零', 0.), ('屏蔽', -torch.inf)]):
        y = 133+i*109
        scores = raw.clone()
        scores[1] = mid
        probs = scores.softmax(0)
        d.label(72, y, label, 18, (AMBER, TEAL)[i], bold=True)
        for j, (score, p) in enumerate(zip(scores, probs)):
            x = 190+j*151
            if i == 0:
                d.label(x, 87, ('空位', '已有棋子', '空位')[j], 17, MUTED)
            d.rect(x-64, y-23, 128, 76, PALE[AMBER if not i and j==1 else TEAL if p else MUTED])
            d.label(x, y, f'{float(score):g}' if score.isfinite() else '−∞', 19, bold=True)
            d.label(x, y+31, f'{float(p):.1%}', 18)
    d.save(emit, 'mask', 315, '每格上方是分数，下方是 softmax 分配的概率。')

    d = Diagram('策略头和价值头怎样更新同一层？')
    for i, (head, target) in enumerate([('策略头', '落点交叉熵'), ('价值头', '胜负平方误差')]):
        y = 115+154*i
        d.arrow(182, 192+(2*i-1)*19, 241, y, BLUE)
        d.node(310, y, 128, head)
        d.arrow(378, y, 424, y, BLUE)
        d.node(501, y, 145, target, color=TEAL)
        dy = 1 if not i else -1
        d.arrow(501, y+dy*26, 501, y+dy*53, TEAL)
        d.arrow(501, y+dy*53, 188, y+dy*53, TEAL)
    d.node(100, 192, 163, '共享特征', '两路梯度相加', TEAL)
    d.label(332, 192, '反向传播', 17, TEAL, bold=True)
    d.save(emit, 'shared-gradient', 320, '蓝线跟着预测走，绿线从两项损失返回共享层。')

    d = Diagram('下一次试走，均分和探索奖励各占多少？')
    tree = search(root, 128, net.predict)
    chosen = select(tree, True, 1.4)
    for i, m in enumerate((F5, chosen)):
        y = 126 + 95*i
        child = tree.children[m]
        q = -child.q
        bonus = 1.4*child.prior*math.sqrt(tree.n+1)/(child.n+1)
        d.label(52, y+13, format_move(m), 21, bold=True)
        d.label(98, y-20, f'{q:+.4f}  +  {bonus:.4f}  =  {q+bonus:+.4f}', 18, INK, 'start')
        d.arrow(371, y+5, 371+2000*q, y+5, BLUE)
        d.arrow(371+2000*q, y+29, 371+2000*(q+bonus), y+29, TEAL)
        d.line(371+2000*q, y+7, 371+2000*q, y+27, MUTED, 1, True)
        d.dot(371+2000*(q+bonus), y+29, 5, TEAL)
    for y in (126,221):
        d.line(371, y-1, 371, y+43, MUTED, 1, True)
    d.label(371, 286, '0', 16, MUTED)
    d.save(emit, 'puct-score', 310, '蓝箭头从零走到根视角均分，绿箭头再加探索奖励。')

    d = Diagram('温度改变抽签权重，搜索票数不变')
    counts = [round(p*12) for p in rows[-1][1]]
    winner = best(counts)
    for i, tau in enumerate((1., .5)):
        y = 129 + i*93
        weights = [v**(1/tau) for v in counts]
        prob = weights[winner]/sum(weights)
        d.label(35, y-25, f'温度 {tau:.1f}', 18, INK, 'start', True)
        d.label(565, y-25, f'{format_move(winner)}   {max(weights):g} / {sum(weights):g} = {prob:.1%}', 18, TEAL, 'end', True)
        strip(d, 35, y+8, 530, [prob, 1-prob], [TEAL, GRID])
        for k in range(1, sum(v>0 for v in counts)-1):
            x = 35+530*(prob+k/sum(weights))
            d.line(x, y-4, x, y+20, 'white')
    d.save(emit, 'temperature', 275, '第 42 手。绿色是最高票点，灰色各段是其余八个点。')

    d = Diagram('样本池装满时，哪些记录会留下？')
    lengths = [sum(len(r.split()) for r in records) for records, *_ in history]
    cap = history[-1][1]
    drop = sum(lengths)-cap
    x, w = 38, 524
    unit = w/sum(lengths)
    for i, (name, n, start, color) in enumerate([('第一轮', lengths[0], 0, BLUE),
                                                ('第二轮新增', lengths[1], lengths[0], TEAL)]):
        d.rect(x+unit*start, 98, unit*n, 46, color, 0)
        d.label(x+unit*(start+n/2), 121, f'{name} {n}', 18, 'white', bold=True)
    for k in (drop, lengths[0]):
        d.line(x+unit*k, 144, x+unit*k, 198, MUTED, 1.5, True)
    strip(d, x, 216, w, [drop, lengths[0]-drop, lengths[1]], [AMBER, BLUE, TEAL])
    for start, n, color in ((0, drop, AMBER), (drop, lengths[0]-drop, BLUE), (lengths[0], lengths[1], TEAL)):
        d.label(x+unit*(start+n/2), 254, n, 19, color, bold=True)
    d.save(emit, 'pool', 280, f'橙色从队首移出，余下 {lengths[0]-drop} 条旧记录和 {lengths[1]} 条新记录。')


    d = Diagram('训练一批样本，权重在哪一步改变？')
    for i, (method, desc, status) in enumerate((
        ('forward', '计算预测与两项损失', '不变'),
        ('zero_grad()', '清空上一批梯度', '不变'),
        ('backward()', '把梯度写到参数旁', '不变'),
        ('step()', 'Adam 读取梯度和历史', '更新'))):
        y = 109+76*i
        color = TEAL if i==3 else BLUE
        d.node(116, y, 180, method, color=color)
        if i<3:
            d.arrow(116, y+26, 116, y+50)
        d.label(336, y, desc, 18)
        d.node(517, y, 118, '权重'+status, color=TEAL if i==3 else MUTED)
    d.save(emit, 'optimizer', 386, '网络预测使用当前权重，下一批读到 step() 写回的新权重。')


def evaluation(emit, root, history):
    net = initialize()
    weights = json.loads((BOOK/'models/trained.json').read_text())['weights']
    net.load_state_dict({k: torch.tensor(v) for k, v in weights.items()})
    trace = []
    tree = search(root, 12, net.predict, trace=trace)
    moves = [path[0] for path, *_ in trace]
    assert len(set(moves)) == 12 and min(moves) == best(visits(tree))
    d = Diagram('同样是一票，先试和先选有什么区别？')
    d.board(root, 60, 117, 32, marks={
        m: (i+1, AMBER if m == min(moves) else BLUE)
        for i, m in enumerate(moves)})
    for i, (m, label) in enumerate(((moves[0], '先验最高'), (min(moves), '并列时编号最小'))):
        d.node(459, 147+109*i, 220, f'{format_move(m)}   第 {moves.index(m)+1} 次试', label, (BLUE, AMBER)[i])
    d.label(459, 344, f'F5   {tree.children[F5].n} 票', 19, MUTED, bold=True)
    d.save(emit, 'tie-break', 411, '训练后网络，种子 7。圆内是访问顺序，每个点只试了一次。')

    d = Diagram('按开局配对，换色后仍从新版看')
    rows = history['evaluation']['7-old']
    for i in range(4):
        x = 182+110*i
        d.label(x, 93, 'ABCD'[i], 18, bold=True)
        a, b = rows[2*i:2*i+2]
        assert a['side'] == 1 and b['side'] == -1 and a['opening'] == b['opening']
        for j, row in enumerate((a,b)):
            z = row['score']
            y = 143+j*66
            d.rect(x-47, y-24, 94, 48, PALE[TEAL if z>0 else AMBER if z<0 else MUTED])
            d.label(x, y, ['负  0', '和  ½', '胜  1'][z+1], 18, INK, bold=True)
        d.label(x, 272, f'{1+(a["score"]+b["score"])/2:g} 分', 18, BLUE, bold=True)
    for j, title in enumerate(('新版执黑', '新版执白', '每对合计')):
        d.label(70, 143+j*65, title, 18)
    d.save(emit, 'paired', 306, f'种子 7，对初始网络。四对棋合计得分率 {(1+sum(r["score"] for r in rows)/8)/2:.2%}。')

    d = Diagram('先平移再取指数，两个分数仍差 1')
    scores = [1000,999]
    shifted = [v-max(scores) for v in scores]
    exp = [math.exp(v) for v in shifted]
    for i, (name, values) in enumerate([('原始分数', scores), ('减去最大值', shifted),
                                        ('取指数', exp), ('归一化', [v/sum(exp) for v in exp])]):
        y = 103+i*70
        d.label(34, y, name, 18, INK, 'start')
        for j, v in enumerate(values):
            x = 249+214*j
            if i:
                d.arrow(x, y-45, x, y-25)
            d.node(x, y, 163, f'{v:.2%}' if i==3 else f'{v:.4g}', color=COLORS[j])
    d.save(emit, 'stable-softmax', 359, '两列始终使用同一个平移量，最大指数被固定在 1。')


def feedback(emit, state, net):
    won = Board.from_record(state.record()+' H6')
    lost = Board.from_record(state.record()+' B7 F5')
    assert won.result == 1 and lost.result == -1 and not Board.from_record(state.record()+' F5').winning_moves(-1)
    d = Diagram('同一个第 41 手，三种走法')
    d.board(state, 62, 120, 33, marks={H6: ('胜',TEAL), F5: ('挡', BLUE), B7: ('实', AMBER)},
            lines=[(won.winning_line,TEAL), (lost.winning_line, BLUE)])
    for i, (a, desc) in enumerate(((H6,'黑方斜线连五'), (F5,'挡住白棋，继续'), (B7,'白方接 F5 获胜'))):
        d.node(466, 142+i*101, 222, format_move(a), desc, (TEAL, BLUE, AMBER)[i])
    d.save(emit, 'fork', 417, '圆标都是空位。绿色是黑方可连成的线，蓝色是白方威胁。')
    twin(emit, 'endings', '同样的前 40 手，换一步就换了赢家', [
        ('实战 · B7 后白下 F5', lost, {}, [(lost.winning_line, BLUE)]),
        ('复盘 · 黑直接走 H6', won, {}, [(won.winning_line, TEAL)])],
        '左图看白棋的斜线，右图看 E3 到 I7 的黑棋。')

    d = Diagram('棋盘上能赢，棋手有多大机会选中？')
    p, _ = net.predict(state)
    masses = [p[H6], p[F5], 1-p[H6]-p[F5]]
    strip(d, 30, 104, 540, masses, (TEAL, BLUE, '#fed7aa'))
    for i,(name, value, result, color) in enumerate(zip(
            ['H6', 'F5', '其余走法'], masses, ['立即赢', '胜负未定', '白棋可立即赢'], (TEAL,BLUE,AMBER))):
        y = 165+i*53
        d.dot(46, y, 7, color)
        d.label(68, y, name, 18, INK, 'start')
        d.label(260, y, f'{value:.3%}', 19, color, bold=True)
        d.label(465, y, result, 18)
    d.save(emit, 'value-mass', 312, f'种子 7 初始网络。即使 F5 算赢，期望回报也至多为 {2*sum(masses[:2])-1:.3f}。')

    d = Diagram('两种抽样，为什么都把 H6 的分数往上推？')
    probs = torch.zeros(2).softmax(0)
    for x, title in zip((96, 302, 507), ('采样与回报', '对数概率梯度', '乘回报后')):
        d.label(x, 94, title, 18, MUTED)
    for i, (a, reward) in enumerate(((H6,won.result),(B7,lost.result))):
        y = 154+i*89
        deriv = torch.eye(2)[i] - probs
        d.node(96, y, 145, f'{format_move(a)}   {reward:+d}', color=TEAL if i==0 else AMBER)
        for x, vec in ((302,deriv), (507,reward*deriv)):
            d.arrow(x-123, y, x-85, y)
            d.node(x, y, 158, ' / '.join(f'{x:+.1f}' for x in vec), color=BLUE if x==302 else TEAL)
    d.save(emit, 'gradient-sign', 295, '两点等概率。每对数按 H6、B7 排列，最右列为上升方向。')

    d = Diagram('同一盘和棋，预期决定优势的符号')
    cases = output('advantage', r'^和棋，估值 ([+\-.\d]+)，优势 ([+\-.\d]+)')
    for i, (base, value) in enumerate(cases):
        x, y = 300+240*float(base), 114+100*i
        d.line(60, y, 540, y, GRID, 3)
        d.arrow(x, y, 300, y, (TEAL, AMBER)[i])
        d.dot(x, y, 6, INK)
        d.label(x, y-24, f'预期 {base}', 17)
        d.label(444 if i==0 else 156, y-23, f'优势 {value}', 18, (TEAL, AMBER)[i], bold=True)
    d.line(300, 79, 300, 239, MUTED, 1, True)
    for x, title in zip((60,300,540), ('负 −1', '和 0', '胜 +1')):
        d.label(x, 254, title, 17, MUTED)
    d.save(emit, 'baseline', 286, '黑点标出落子前的估值，箭头从预期指向实际回报。')

    d = Diagram('三种反馈，分别把哪个分数往上推？')
    values = output('learning-signals', r'^(示范|单次采样|搜索) (B7|H6) 梯度 ([+\-.\d]+)')
    for x,t in ((115,'反馈来源'), (313,'B7'), (488,'H6')):
        d.label(x, 93, t, 18, MUTED, bold=True)
    assert len(values)==6
    for i, (kind, a, value) in enumerate(values):
        x, y = (313,488)[i%2], 147+75*(i//2)
        assert a == ('B7','H6')[i%2]
        if not i%2:
            d.label(115, y, kind, 18)
        up = float(value)<0
        color = TEAL if up else AMBER
        d.rect(x-82, y-27, 164, 54, PALE[color])
        d.label(x-14, y, value, 18, color, bold=True)
        k = 11 if up else -11
        d.arrow(x+58, y+k, x+58, y-k, color)
    d.save(emit, 'signals', 347, '数字是损失对分数的偏导。箭头沿负梯度，仅看这个分数。')

    d = Diagram('四连奖如何让输棋也能拿高分？')
    plans = output('reward-shaping', r'^([A-I1-9 ]+) ([-.\d]+) ([-.\d]+) ([-.\d]+)$')
    assert len(plans)==3
    for j, (s, score, bonus, phi) in enumerate(plans):
        y = 135+j*75
        for i, m in enumerate(s.split()):
            x = 49+i*70
            if i:
                d.arrow(x-48, y, x-25, y)
            d.dot(x, y, 22, 'white' if i%2 else INK, MUTED)
            d.label(x, y, m, 17, INK if i%2 else 'white', bold=True)
            if m in ('D3','I2'):
                d.dot(x+16,y-16,8,AMBER,'white',2)
        for i, v in enumerate((score,bonus,phi)):
            x = 335+97*i
            color = TEAL if float(v)>0 else AMBER
            d.rect(x-40,y-21,80,42,PALE[color])
            d.label(x, y, f'{float(v):+.1f}', 18, color, bold=True)
    for x, title in zip((156,335,432,529), ('计划', '胜负', '四连奖', '势函数')):
        d.label(x, 87, title, 17, MUTED)
    d.save(emit, 'plans', 332, '每个橙点都能领一次奖励。最后一行在终局前领了两次。')


def thinking(emit, state, seed, net):
    trace = []
    search(state, 35, net.predict, seed=seed, trace=trace)
    d = Diagram('给第 41 手的每次试走排个队')
    for i, (path, *_) in enumerate(trace):
        x, y = 55+i%7*82, 101+i//7*56
        m = path[0]
        d.rect(x-33, y-19, 66, 38, TEAL if m==H6 else PALE[BLUE])
        d.label(x, y, format_move(m), 19, 'white' if m==H6 else BLUE, bold=True)
    assert [i+1 for i,row in enumerate(trace) if row[0][0]==H6]==[34,35]
    d.save(emit, 'search-trace', 364, '逐行从左向右读。最后两次连续试 H6，先追平再反超。')

    d = Diagram('更新一代后，从哪里重新开始？')
    lengths = output('policy-iteration', r'^\d 长度 (\d+) 覆盖点')
    d.node(300, 116, 268, '第 0 代自弈', f'{lengths[0]} 手，保存每手的票数')
    d.arrow(300, 154, 300, 185)
    d.node(300, 212, 266, '训练得到第 1 代', color=TEAL)
    for i,(name, detail) in enumerate([('从空盘重下', f'新棋谱共 {lengths[1]} 手'), ('回到旧盘第 41 手', '只重算这一手的票数')]):
        x = 158+i*284
        d.arrow(300+(i*2-1)*65, 237, x, 280)
        d.node(x, 320, 250, name, detail, (BLUE, AMBER)[i])
    d.save(emit, 'reanalyse', 383, '左路生成新的对局，右路复用前缀，原来的胜负记录保留。')

    d = Diagram('老师的票，学生的训练题和新题')
    labels = ('教师答原题', '学生答原题', '学生答斜线题')
    results = output('search-distillation', r'^(\d+) 0 训练 ([.\d]+) .*?留出 ([.\d]+) ')
    counts = dict(output('search-distillation', r'^教师 (\d+) 首选正确 (\d+)'))
    for i, (budget, original, unseen) in enumerate(results):
        x = 269+i*203
        d.label(x, 98, f'教师搜 {budget} 次', 18, COLORS[i], bold=True)
        for j, rate in enumerate((int(counts[budget])/16, float(original), float(unseen))):
            y = 154+j*69
            if not i:
                d.label(90, y, labels[j], 18)
            d.rect(x-86, y-21, 172, 42, PALE[COLORS[i]])
            d.rect(x-86, y+16, 172*rate, 5, COLORS[i], 2)
            d.label(x, y-2, f'{rate:.1%}', 19, COLORS[i], bold=True)
    d.save(emit, 'teacher-transfer', 344, '学生答题时关掉搜索。学生两行取三个初始化的平均值。')

    times = json.loads((ROOT/'scripts/data/tinyzero-advanced-timings.json').read_text())['22']
    d = Diagram('同一份权重复用 100 局，总耗时怎样累积？')
    for i in range(5):
        y = 334-i*51
        d.line(78, y, 485, y, GRID, 1)
        d.label(63, y, f'{i/2:g}', 16, MUTED, 'end')
        d.label(78+i*101.75, 360, f'{i*25}', 16, MUTED)
    d.label(45, 88, '秒', 17)
    d.label(530, 360, '局数', 17)
    for i, (label, vals) in enumerate(times.items()):
        a, b, _, _, cost, total, _ = vals
        assert abs(a+b+100*cost-total)<1e-6
        y = 334-total*102
        color = (BLUE, TEAL, AMBER, '#7046a6')[i]
        d.line(78, 334-(a+b)*102, 485, y, color, 3)
        d.dot(485, y, 4, color)
        d.label(500, y + (-10, 0, 10, 0)[i], label, 17, color, 'start', True)
    d.save(emit, 'cost', 384, '标注为宽度 / 每手模拟次数。截距含造题和训练，斜率为每局耗时。')


def practice(emit, net):
    record = 'A1 F9 B1 H7 C1 I5 D1 C6 E1'
    game = Board.from_record(record)
    d = Diagram('从九手棋谱里抽出黑方的示范')
    for i, m in enumerate(game.moves):
        x = 52+62*i
        d.label(x, 95, i+1, 16, MUTED)
        d.dot(x, 141, 24, 'white' if i%2 else INK, MUTED)
        d.label(x, 141, format_move(m), 19, INK if i%2 else 'white', bold=True)
        if not i%2:
            d.arrow(x, 170, x, 207, TEAL)
            d.node(x, 236, 92 if i else 84, f'前 {i} 手', color=TEAL)
    d.save(emit, 'prefix', 285, '每个黑子配一份落子前的快照。白方落子保留在后续输入里。')

    turn = prefix(record, 8)
    tree = search(turn, 64, net.predict)
    action = game.moves[-1]
    assert best(visits(tree)) == action
    count = tree.children[action].n
    twin(emit, 'whose-turn', '同一个 E1，谁在决定下一手？', [
        ('白走 · 可以堵住', prefix(record,7), {action: ('挡',BLUE)}, []),
        ('黑走 · 可以取胜', turn, {action: ('胜',TEAL)}, [])],
        f'右图示范把全部概率给 E1，重搜给它 {count} / {tree.n} 票。')

    b = Board.from_record('C5 A1 D5 F2 E5 H8 F5')
    left, right = b.winning_moves(1)
    decisions = []
    for m in b.legal_moves():
        b.play(m)
        assert b.winning_moves(1)
        if m in (left,right):
            a, = b.winning_moves(1)
            decisions.append((f'白堵 {format_move(m)}，黑下 {format_move(a)}', Board.from_record(b.record()),
                              {a: ('胜',TEAL)}, []))
        b.undo()
    twin(emit, 'proof', '黑走 F5 后，白棋能同时封住两端吗？', decisions,
         f'白棋共有 {len(b.legal_moves())} 种应手。若不堵两端，黑棋任选一端都赢。')

    b, a = puzzles(16,415,('进攻',))[0]
    rotated = remap(b, lambda m: transform(m, 1))
    target = transform(a, 1)
    assert rotated.winning_moves(1)==[target]
    twin(emit, 'rotation', '顺时针旋转整盘，答案也要转', [
        (f'原题 · {format_move(a)}', b, {a: ('胜',TEAL)}, [(winning_line(b, a),TEAL)]),
        (f'转过直角 · {format_move(target)}', rotated, {target: ('胜',TEAL)}, [(winning_line(rotated, target),TEAL)])],
        '先跟着黑棋四颗子找缺口，再检查每颗白子的位置。')

    d = Diagram('看一个位置时，信息从哪里来？')
    for i, label in enumerate(('局部卷积', '全局注意力')):
        x, y = 160+280*i, 195
        for r in range(-4,5):
            for c in range(-4,5):
                active = i or max(abs(c), abs(r))<=1
                d.rect(x+24*c-10, y+24*r-10, 20, 20, PALE[COLORS[i]] if active else '#e5e9ef', 3)
                if active and (r or c):
                    d.dot(x+24*c, y+24*r, 3.5, COLORS[i])
        d.dot(x, y, 9, INK)
        d.label(x, 329, label, 19, COLORS[i], bold=True)
    d.save(emit, 'receptive-field', 361, '只看一层。左边使用 3 × 3 卷积核，右边允许访问全部位置。')


def human(emit):
    d = Diagram('从 15 × 15 原谱取出中央九行九列')
    b = prefix(GAMES[0][1], 4)
    d.board(b, 43, 101, 18, size=15, axes=False, crop=True)
    sgf = re.findall(r';[BW]\[([a-o]{2})\]', FIRST_SGF)
    for i, (src, m) in enumerate(zip(sgf, b.moves)):
        y = 139+i*54
        assert (ord(src[1])-100)*9+ord(src[0])-100 == m
        d.dot(356, y, 11, 'white' if i%2 else INK, MUTED)
        d.label(414, y, src, 20)
        d.arrow(449, y, 497, y, TEAL)
        d.label(541, y, format_move(m), 20, TEAL, bold=True)
    d.label(414, 92, 'SGF', 17, MUTED)
    d.label(538, 92, '新坐标', 17, MUTED)
    d.label(450, 363, '先读列，再读行', 18, MUTED)
    d.save(emit, 'sgf', 393, '第 001 盘前四手。绿色区域左上角 dd 对齐 A1，右下角 ll 对齐 I9。')

    d = Diagram('第二手选了不同落点，第三手还能照抄吗？')
    first, second, third = GAMES[0][1].split()[:3]
    suggestion = GAMES[0][2].split()[1]
    d.node(300, 108, 206, f'黑棋首手 {first}')
    for i, (source, m, desc) in enumerate([('真人',second,f'实战第三手 {third}'), ('引擎建议',suggestion,'新局面，需重新评估')]):
        x = 160+i*280
        d.arrow(300+(-1 if not i else 1)*66, 135, x, 174)
        d.node(x, 202, 211, f'{source}  {m}', color=(TEAL, AMBER)[i])
        d.arrow(x, 230, x, 267)
        d.node(x, 295, 254, desc, color=(TEAL, AMBER)[i])
    d.save(emit, 'distribution-shift', 352, '老师给右路的建议只针对第一手之后。原谱只走了左路。')

    d = Diagram('同一个网络，哪些权重被改写？')
    rows = output('human-games', r'^(\w+) 模仿后权重变化 (True|False) 自弈后权重变化 (True|False)')
    assert [x[0] for x in rows] == ['shared','policy','value']
    for i, (label, sub) in enumerate((('模仿真人','落点'),('自我对弈','搜索分布与胜负'))):
        x = 249+210*i
        d.label(x, 97, label, 19, INK, bold=True)
        d.label(x, 125, sub, 17, MUTED)
        for j, row in enumerate(rows):
            y = 179+j*66
            if not i:
                d.label(80, y, ['共享层','策略头','价值头'][j], 18)
            changed = row[i+1]=='True'
            d.node(x, y, 168, '已更新' if changed else '保持原值', color=TEAL if changed else MUTED)
    d.save(emit, 'weight-change', 353, '种子 7 真人组。每列均与该阶段开始时的权重矩阵比较。')

    d = Diagram('一次挑战失败，下一轮从哪份权重开始？')
    d.node(300, 113, 276, '候选者未通过挑战', '保留现任冠军', AMBER)
    for i, (name, desc) in enumerate((('续练','从候选者继续'),('回退','从冠军重新出发'))):
        x = 157+286*i
        d.arrow(300+(2*i-1)*67, 152, x, 190)
        d.node(x, 229, 238, name, desc, (BLUE, AMBER)[i])
        d.arrow(x, 269, 300+(2*i-1)*74, 305)
    d.node(300, 345, 379, '用新一轮随机数再练三盘', '两条路线各自挑战各自的冠军', TEAL)
    d.save(emit, 'retry', 402, '两路始终保留第 0 轮模仿版，用同一基准观察长期进步。')

    d = Diagram('交换黑白之后，样本仍跟着棋手走')
    n, m = output('two-agents', r'两边各自的样本数 \((\d+), (\d+)\)')[0]
    for i, (label, count) in enumerate((('甲',n),('乙',m))):
        x = 240+221*i
        color = COLORS[i]
        d.label(x, 92, f'棋手{label}', 19, color, bold=True)
        for j in (0,1):
            y = 144+j*71
            if not i:
                d.label(73,y,('第一局','第二局')[j],18)
            d.rect(x-89,y-23,178,46,PALE[color])
            d.dot(x-50,y,13,INK if i==j else 'white',MUTED)
            d.label(x+16,y,'执黑先走' if i==j else '执白后走',18)
        d.arrow(x, 244, x, 284, color)
        d.node(x, 324, 190, f'{label}池 · {count} 条', f'只更新{label}的权重', color)
    d.save(emit, 'ownership', 388, '独立组，种子 7 第一轮。每人各更新八次，共享组统一更新十六次。')

    b, target = puzzles(24,302,('防守',))[0]
    race, win = next((b, a) for b,a in puzzles(24,303,('冲突',)) if a not in b.winning_moves(-1))
    twin(emit, 'opportunity', '漏防率的分母该包括哪一题？', [
        (f'防守题 · 只能堵 {format_move(target)}', b, {target: ('挡', BLUE)}, []),
        (f'冲突题 · 先赢 {format_move(win)}', race,
         {win: ('胜',TEAL), **{a: ('挡', BLUE) for a in race.winning_moves(-1)}}, [])],
         '蓝标是白棋的胜点，绿标是黑棋的胜点。只有左图计入漏防率。')

    d = Diagram('同样的比赛，改变结算顺序')
    rows = output('league', r'^(\S+) 正序 ([.\d]+) .*?逆序 ([.\d]+) ')
    for i, (name, forward, reverse) in enumerate(rows):
        y = 125+i*63
        d.label(65, y, name, 18, INK)
        for j, value in enumerate((forward, reverse)):
            x = 136+(float(value)-1350)*.78
            d.line(136, y-9+18*j, x, y-9+18*j, COLORS[j], 4)
            d.dot(x, y-9+18*j, 5, COLORS[j])
            d.label(522, y-14+28*j, f'{float(value):.1f}', 17, COLORS[j], bold=True)
    for value in (1350,1500,1650):
        x = 136+(value-1350)*.78
        d.line(x, 103, x, 338, GRID, 1, True)
        d.label(x, 83, value, 16, MUTED)
    d.label(522, 83, '平均 Elo', 17, MUTED)
    d.save(emit, 'elo', 354, '蓝线按正序结算，绿线按逆序结算。起评分均为 1500。')


def studio(emit):
    d = Diagram('推理模型和训练断点各带走什么？')
    for i, (name, sub) in enumerate([('导出模型','载入棋盘'), ('本机训练断点','恢复下一局训练')]):
        x = 156+288*i
        d.label(x, 94, name, 20, COLORS[i], bold=True)
        for j, item in enumerate(('权重和偏置', '优化器动量', '经验池与轮次')):
            active = i or j==0
            d.node(x, 146+j*60, 235, item if active else '—', color=COLORS[i] if active else MUTED)
        d.arrow(x, 293, x, 324, COLORS[i])
        d.label(x, 351, sub, 18, bold=True)
    d.save(emit, 'snapshot', 385, '这里只列候选者。浏览器还保存陪练、冠军和已学习的棋谱。')

    d = Diagram('八局拿到多少分，候选者才能晋级？')
    results = output('training-lab', r'^(\d+) 得分 ([.\d]+) 晋级 (True|False) 冠军轮次 (\d+)')
    for i, (seed, score, passed, stage) in enumerate(results):
        y = 136+i*76
        color = TEAL if passed=='True' else AMBER
        d.label(71, y, f'种子 {seed}', 18)
        for j in range(16):
            d.rect(133+20*j, y-15, 17, 30, color if j<2*float(score) else GRID, 2)
        d.label(515, y-12, f'{score} 分', 18, color, bold=True)
        d.label(515, y+15, f'冠军第 {stage} 轮', 16)
    d.line(291.5, 106, 291.5, 320, INK, 2, True)
    d.label(292, 87, '4 分', 18, bold=True)
    d.save(emit, 'gate', 337, '每格半分，四个开局共八局。恰好四分仍保留旧冠军。')

    d = Diagram('同一手棋可以留下三种不同的反馈')
    for j, (name, detail, method) in enumerate((
        ('示范', '选 H6', '监督微调'),
        ('偏好', 'H6 优于 B7', '偏好学习'),
        ('轨迹', 'B7 → F5 → 黑负', '验证结果'))):
        y = 120+j*89
        d.node(102, y, 142, name, color=COLORS[j])
        d.arrow(178, y, 201, y)
        d.label(306, y, detail, 18, bold=True)
        d.arrow(408, y, 431, y)
        d.node(505, y, 134, method, color=COLORS[j])
    d.save(emit, 'feedback', 355, '起点都是前 40 手。只走到 B7 时，裁判还不能给出终局奖励。')

    d = Diagram('同一道题，六次采样')
    indices = torch.multinomial(torch.tensor([.25,.5,.25]), 6, replacement=True,
                                generator=torch.Generator().manual_seed(17))
    answers = [41+i for i in indices.tolist()]
    reward = [int(v==17+25) for v in answers]
    assert str(reward) == output('post-training', r'^奖励 (\[.*?\]) 组内优势')[0]
    avg = sum(reward)/len(reward)
    std = math.sqrt(sum((r-avg)**2 for r in reward)/len(reward))
    assert avg == std == .5
    for j, name in enumerate(('回答','奖励','优势')):
        d.label(64, 149+60*j, name, 18)
    d.label(339, 95, '17 + 25 = ?', 22, INK, bold=True)
    for i, (answer, r) in enumerate(zip(answers, reward)):
        x = 154+74*i
        for j, v in enumerate((answer,r,f'{(r-avg)/std:+g}')):
            d.node(x, 149+j*60, 59, str(v), color=(TEAL if r else AMBER) if j else MUTED)
    d.save(emit, 'group', 319, '本组奖励均值 0.5，标准差 0.5。每列先减均值，再除以标准差。')


def draw(emit):
    root = Board.from_record(PUZZLE)
    state, samples, seed = turning_point()
    net = initialize()
    history = json.loads((BOOK/'models/history.json').read_text())
    overview(emit)
    opening(emit, root)
    search_basics(emit, root, net, history['training']['7'], samples)
    evaluation(emit, root, history)
    feedback(emit, state, net)
    thinking(emit, state, seed, net)
    practice(emit, net)
    human(emit)
    studio(emit)
