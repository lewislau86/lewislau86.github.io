---
title: "TinyZero 第 26 章 · 哪种网络更懂棋形（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/inductive-bias) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/inductive-bias.ipynb) · <a href="/tinyzero/notebooks/inductive-bias.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/inductive-bias.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/inductive-bias.ipynb)

点「打开实验室」编辑并下载副本。运行请用 Colab 或装有 PyTorch 的本地 Jupyter。
:::

# TinyZero 第 26 章 · 哪种网络更懂棋形

[返回正文](/tinyzero/inductive-bias) · Python 3.10+ 和 PyTorch，CPU 即可。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

::: details 项目源码 · board.py

<p class="nb-label">In [1]</p>

```python
"""9×9 自由五子棋。黑先，无禁手，长连也赢。"""

from numbers import Integral
import re

SIZE = 9
BLACK, EMPTY, WHITE = 1, 0, -1
COLUMNS = "ABCDEFGHI"
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def parse_move(coord: str) -> int:
    """把棋谱坐标转成从 0 开始的行优先动作编号，A1 为 0。"""
    coord = coord.strip().upper()
    if not re.fullmatch(r"[A-I][1-9]", coord):
        raise ValueError("坐标应在 A1 到 I9 之间")
    return (int(coord[1]) - 1) * SIZE + COLUMNS.index(coord[0])


def format_move(move: int) -> str:
    if isinstance(move, bool) or not isinstance(move, Integral) or not 0 <= move < SIZE**2:
        raise ValueError("动作编号应为 0 到 80 的整数")
    row, col = divmod(int(move), SIZE)
    return f"{COLUMNS[col]}{row + 1}"


class Board:
    def __init__(self):
        self._cells = [EMPTY] * (SIZE * SIZE)
        self._moves: list[int] = []
        # None 表示仍在对局，0 表示和棋，+1 和 -1 分别表示黑胜和白胜。
        self._result: int | None = None

    @property
    def result(self) -> int | None:
        return self._result

    @property
    def turn(self) -> int:
        return BLACK if len(self._moves) % 2 == 0 else WHITE

    @property
    def moves(self) -> tuple[int, ...]:
        return tuple(self._moves)

    @property
    def cells(self):
        """返回快照，后续落子不会改变已经保存的训练样本。"""
        # 只有读取训练张量时才需要 NumPy。对局、回放与网页使用标准库。
        import numpy as np
        return np.array(self._cells, dtype=np.int8).reshape(SIZE, SIZE)

    def legal_moves(self) -> list[int]:
        if self.result is not None:
            return []
        return [m for m, value in enumerate(self._cells) if value == EMPTY]

    def _line(self, move: int, side: int) -> tuple[int, ...]:
        """把候选点算作一子，沿同一条线向两边延伸。"""
        row, col = divmod(move, SIZE)
        for dr, dc in DIRECTIONS:
            line = [move]
            for step in (-1, 1):
                r, c = row + step * dr, col + step * dc
                while 0 <= r < SIZE and 0 <= c < SIZE and self._cells[r * SIZE + c] == side:
                    line.append(r * SIZE + c)
                    r += step * dr
                    c += step * dc
            if len(line) >= 5:
                return tuple(sorted(line))
        return ()

    @property
    def winning_line(self) -> tuple[int, ...]:
        return self._line(self._moves[-1], self.result) if self.result else ()

    def winning_moves(self, side: int) -> list[int]:
        if side not in (BLACK, WHITE):
            raise ValueError("只能查询黑方或白方")
        return [m for m in self.legal_moves() if self._line(m, side)]

    def play(self, move: int) -> None:
        if self.result is not None:
            raise ValueError("对局已经结束")
        coord = format_move(move)
        move = int(move)
        if self._cells[move] != EMPTY:
            raise ValueError(f"{coord} 已经有棋子")
        side = self.turn
        self._cells[move] = side
        self._moves.append(move)
        if self._line(move, side):
            self._result = side
        elif len(self._moves) == SIZE**2:
            self._result = EMPTY

    def undo(self) -> int:
        if not self._moves:
            raise ValueError("空棋盘无法悔棋")
        move = self._moves.pop()
        self._cells[move] = EMPTY
        # play 禁止在终局继续落子，因此撤回一步一定回到未结束的状态。
        self._result = None
        return move

    def record(self) -> str:
        return " ".join(map(format_move, self._moves))

    @classmethod
    def from_record(cls, record: str) -> "Board":
        board = cls()
        for index, coord in enumerate(record.split(), 1):
            try:
                board.play(parse_move(coord))
            except ValueError as error:
                raise ValueError(f"第 {index} 手 {coord} 无效，{error}") from error
        return board

    def __str__(self) -> str:
        symbols = {BLACK: "X", WHITE: "O", EMPTY: "."}
        lines = ["  " + " ".join(COLUMNS)]
        for row in range(1, SIZE + 1):
            cells = self._cells[(row - 1) * SIZE:row * SIZE]
            lines.append(f"{row} " + " ".join(symbols[x] for x in cells))
        return "\n".join(lines)
```

:::

::: details 项目源码 · players.py

<p class="nb-label">In [2]</p>

```python
"""两种无需训练的基线。玩家只选择动作，落子由调用方负责。"""

from random import Random



class RandomPlayer:
    def __init__(self, seed: int | None = None):
        self._rng = Random(seed)

    def choose(self, board: Board) -> int:
        moves = board.legal_moves()
        if not moves:
            raise ValueError("对局已经结束")
        return self._rng.choice(moves)


class RulePlayer(RandomPlayer):
    def choose(self, board: Board) -> int:
        # 先赢，再挡。多处可选时用本玩家的随机数生成器打破平局。
        for side in (board.turn, -board.turn):
            wins = board.winning_moves(side)
            if wins:
                return self._rng.choice(wins)
        return super().choose(board)
```

:::

::: details 项目源码 · search.py

<p class="nb-label">In [3]</p>

```python
"""纯 UCT 和网络引导的 PUCT 共用同一棵树。"""

import math
from random import Random


def rollout(board, rng):
    """直接在传入的副本上走到终局，返回黑方分数。"""
    moves = board.legal_moves()
    rng.shuffle(moves)
    while board.result is None:
        board.play(moves.pop())
    return board.result


class Node:
    def __init__(self, prior=1.0):
        self.prior = prior
        self.n = 0
        self.w = 0.0
        self.children = {}

    @property
    def q(self):
        return self.w / self.n if self.n else 0.0


def backup(path, value):
    # 每个节点都记录轮到该节点行动的一方的收益。
    for node in reversed(path):
        node.n += 1
        node.w += value
        value = -value


def select(parent, guided, c):
    def score(move):
        child = parent.children[move]
        if guided:
            bonus = c * child.prior * math.sqrt(parent.n + 1) / (1 + child.n)
        elif child.n == 0:
            return math.inf
        else:
            bonus = c * math.sqrt(math.log(parent.n + 1) / child.n)
        return -child.q + bonus

    return max(parent.children, key=score)


def expand(node, board, evaluate, rng):
    moves = board.legal_moves()
    rng.shuffle(moves)  # 相同分数时按打乱后的插入顺序选择
    if evaluate is None:
        node.children = {m: Node(1 / len(moves)) for m in moves}
        return None
    policy, value = evaluate(board)
    node.children = {m: Node(policy[m]) for m in moves}
    return value


def search(board, budget, evaluate=None, seed=42, c=1.4, trace=None):
    if board.result is not None or budget < 1:
        raise ValueError("需要未结束的棋局和正整数预算")
    rng, root = Random(seed), Node()
    expand(root, board, evaluate, rng)
    # 复用一块试验棋盘，每次回到根局面。
    trial = Board.from_record(board.record())
    start = len(board.moves)
    for _ in range(budget):
        node, path = root, [root]
        while node.children:
            move = select(node, evaluate is not None, c)
            trial.play(move)
            node = node.children[move]
            path.append(node)
        side = trial.turn
        if trial.result is not None:
            value = side * trial.result
        else:
            value = expand(node, trial, evaluate, rng)
            if value is None:
                value = side * rollout(trial, rng)
        backup(path, value)
        if trace is not None:
            trace.append((trial.moves[start:start + len(path) - 1], value, root.w))
        while len(trial.moves) > start:
            trial.undo()
    return root


def visits(root):
    policy = [0.0] * 81
    for m, child in root.children.items():
        policy[m] = child.n / root.n
    return policy


def best(policy):
    return max(range(81), key=policy.__getitem__)
```

:::

::: details 项目源码 · network.py

<p class="nb-label">In [4]</p>

```python
"""小型双头网络，CPU 即可训练。"""

import torch
from torch import nn


def encode(board):
    x = torch.zeros(2, 9, 9)
    for i, m in enumerate(board.moves):
        side = 1 if i % 2 == 0 else -1
        x[int(side != board.turn), m // 9, m % 9] = 1
    return x


def masked(logits, x):
    occupied = x.sum(dim=1).flatten(1).bool()
    return logits.masked_fill(occupied, -torch.inf).softmax(dim=1)


class TinyNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.shared = nn.Linear(162, 32)
        self.policy = nn.Linear(32, 81)
        self.value = nn.Linear(32, 1)

    def forward(self, x):
        h = self.shared(x.flatten(1)).relu()
        return self.policy(h), self.value(h).tanh().squeeze(1)

    @torch.no_grad()
    def predict(self, board):
        if board.result is not None:
            raise ValueError("终局直接按规则计分")
        x = encode(board).unsqueeze(0)
        logits, value = self(x)
        return masked(logits, x)[0].tolist(), value.item()


def losses(model, x, pi, z):
    logits, value = model(x)
    # 训练用全部 81 个分数，非法位置目标为 0。推理再严格屏蔽。
    policy_loss = -(pi * logits.log_softmax(dim=1)).sum(dim=1).mean()
    value_loss = (value - z).square().mean()
    return policy_loss, value_loss


def initialize(seed=7):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    return TinyNet()
```

:::

::: details 项目源码 · training.py

<p class="nb-label">In [5]</p>

```python
"""从空盘采样，两轮小规模自我对弈训练。"""

from collections import deque
from io import BytesIO
from random import Random
import torch


def self_play(model, rng, budget=12):
    board, pending = Board(), []
    while board.result is None:
        tree = search(board, budget, model.predict, seed=rng.randrange(2**31))
        pi = visits(tree)
        pending.append((encode(board), pi, board.turn))
        action = rng.choices(range(81), weights=pi)[0]
        board.play(action)
    samples = [(x, pi, side * board.result) for x, pi, side in pending]
    return board, samples


def reload_weights(model):
    stream = BytesIO()
    torch.save(model.state_dict(), stream)
    stream.seek(0)
    restored = initialize()
    restored.load_state_dict(torch.load(stream, weights_only=True))
    assert all(torch.equal(a, b) for a, b in zip(model.parameters(), restored.parameters()))
    return restored


def batch_plan(rounds, steps):
    generator = torch.Generator().manual_seed(99)
    return torch.rand(rounds, steps, 32, generator=generator)


def train(seed=7, rounds=2, games=3, steps=16, budget=12):
    model = initialize(seed)
    rng = Random(2026)
    plan = batch_plan(rounds, steps)
    pool, history = deque(maxlen=256), []
    for iteration in range(rounds):
        records = []
        for _ in range(games):
            board, samples = self_play(model, rng, budget)
            records.append(board.record())
            pool.extend(samples)

        # 每轮重建优化器，检查点只保存推理权重。
        optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
        for fractions in plan[iteration]:
            batch = [pool[int(f * len(pool))] for f in fractions.tolist()]
            x, pi, z = zip(*batch)
            p, v = losses(model, torch.stack(x), torch.tensor(pi), torch.tensor(z).float())
            optimizer.zero_grad()
            (p + v).backward()
            optimizer.step()
        model = reload_weights(model)
        history.append((records, len(pool), p.item(), v.item()))
    return model, history
```

:::

::: details 项目源码 · arena.py

<p class="nb-label">In [6]</p>

```python
"""留出开局，与固定对手及初始权重交换先后手。"""


OPENINGS = ("E5 D5 F6 C3", "D4 E6 F3 G4", "C7 D3 E7 F5", "F4 E6 D6 G3")


def canonical(board):
    # 忽略同色棋子的先后顺序，取正方形八个对称变换中的最小表示。
    variants = []
    for mirror in (False, True):
        stones = [(m // 9, 8 - m % 9 if mirror else m % 9, i % 2)
                  for i, m in enumerate(board.moves)]
        for _ in range(4):
            variants.append(tuple(sorted(stones)))
            stones = [(c, 8 - r, side) for r, c, side in stones]
    return min(variants)


def check_split(history):
    held = {canonical(Board.from_record(s)) for s in OPENINGS}
    assert len(held) == len(OPENINGS)
    for records, *_ in history:
        for record in records:
            prefix = " ".join(record.split()[:4])
            assert canonical(Board.from_record(prefix)) not in held


def duel(model, rival, opening, side):
    board = Board.from_record(opening)
    while board.result is None:
        if board.turn == side:
            move = best(model.predict(board)[0])
        else:
            move = rival(board)
        board.play(move)
    return side * board.result, board.record()


def arena(model, original, opponent, games=None):
    results = []
    for i, opening in enumerate(OPENINGS):
        for side in (1, -1):
            if opponent == "rule":
                rival = RulePlayer(100 + i).choose
            elif opponent == "old":
                rival = lambda b: best(original.predict(b)[0])
            else:
                raise ValueError("对手应为 old 或 rule")
            result, record = duel(model, rival, opening, side)
            if games is not None:
                games.append(dict(opening=opening, side=side, score=result, record=record))
            results.append(result)
    return [results.count(s) for s in (1, 0, -1)]
```

:::

::: details 项目源码 · metrics.py

<p class="nb-label">In [7]</p>

```python
"""同一组初始种子，分别报告均值及最小最大值。"""

from statistics import mean

SEEDS = (7, 17, 27)


def span(values):
    values = list(map(float, values))
    return f"{mean(values):.3f} [{min(values):.3f}, {max(values):.3f}]"
```

:::

::: details 项目源码 · tactics.py

<p class="nb-label">In [8]</p>

```python
"""按棋形生成可回放的一步题，答案由裁判重新计算。"""

from random import Random


def transform(m, k):
    r, c = divmod(m, 9)
    if k >= 4:
        c = 8 - c
    for _ in range(k % 4):
        r, c = c, 8 - r
    return 9*r + c


def remap(board, fn):
    new = Board()
    for move in board.moves:
        new.play(fn(move))
    return new


def answers(board):
    wins = board.winning_moves(board.turn)
    danger = board.winning_moves(-board.turn)
    if wins:
        return ("冲突" if danger else "进攻"), wins
    if len(danger) == 1:
        return "防守", danger
    return "未知", []


def puzzles(n, seed, kinds=("进攻", "防守", "冲突"), diagonal=False):
    """每类 n 道。横竖题和斜线题按目标线方向拆开。"""
    rng, result, seen = Random(seed), [], set()
    for kind in kinds:
        count = 0
        for _ in range(5000):
            def line():
                step = 10 if diagonal else 1
                start = rng.randrange(5 if diagonal else 9)*9 + rng.randrange(5)
                gap = rng.randrange(5)
                k = rng.randrange(8)
                return [transform(start + i*step, k) for i in range(5) if i != gap]
            black = line() if kind != "防守" else rng.sample(range(81), 4)
            white = line() if kind != "进攻" else rng.sample(range(81), 4)
            if len(set(black + white)) != 8:
                continue
            board = Board()
            for a, b in zip(black, white):
                board.play(a)
                board.play(b)
            label, targets = answers(board)
            if label != kind or len(targets) != 1 or canonical(board) in seen:
                continue
            result.append((board, targets[0]))
            seen.add(canonical(board))
            count += 1
            if count == n:
                break
        assert count == n
    return result
```

:::

::: details 项目源码 · practice.py

<p class="nb-label">In [9]</p>

```python
"""固定抽样计划，区分已知落点和未知胜负。"""

import torch


def one_hot(a):
    return [float(i == a) for i in range(81)]


def pack(items):
    return [(encode(b), one_hot(a), None) for b, a in items]


def schedule(size, steps=32, batch=16, seed=99):
    gen = torch.Generator().manual_seed(seed)
    return torch.randint(size, (steps, batch), generator=gen).tolist()


def fit(model, data, batches, lr=0.003):
    """每次调用开始一轮新 Adam。整轮统一使用或忽略胜负。"""
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    history = []
    for indexes in batches:
        x, pi, z = zip(*(data[i] for i in indexes))
        x, pi = torch.stack(x), torch.tensor(pi, dtype=torch.float32)
        if z[0] is None:
            assert all(v is None for v in z)
            logits, _ = model(x)
            p = -(pi * logits.log_softmax(1)).sum(1).mean()
            v = p.new_zeros(())
        else:
            p, v = losses(model, x, pi, torch.tensor(z).float())
        opt.zero_grad()
        (p + v).backward()
        opt.step()
        history.append((p.item(), v.item()))
    return history


def choose_move(model, board, budget=0):
    if budget:
        return best(visits(search(board, budget, model.predict)))
    return best(model.predict(board)[0])


def accuracy(model, items, budget=0):
    return sum(choose_move(model, b, budget) == a for b, a in items) / len(items)
```

:::

## 1. 四个学生，共用一份答案

输入仍是两层棋盘。局部卷积和残差块共享位置上的权重，注意力加入可学习位置。

<p class="nb-label">In [10]</p>

```python
from time import perf_counter
from statistics import mean
import torch
from torch import nn

class Spatial(TinyNet):
    def __init__(self, kind):
        nn.Module.__init__(self)
        self.kind = kind
        if kind == "注意力":
            self.embed = nn.Linear(2, 24)
            self.pos = nn.Parameter(torch.randn(1, 81, 24)*0.02)
            self.block = nn.TransformerEncoderLayer(24, 4, 64, dropout=0., batch_first=True)
        else:
            self.embed = nn.Conv2d(2, 20, 3, padding=1)
            self.block = nn.Sequential(nn.Conv2d(20, 20, 3, padding=1), nn.ReLU(),
                                       nn.Conv2d(20, 20, 3, padding=1))
        width = 24 if kind == "注意力" else 20
        self.policy = nn.Linear(width, 1)
        self.value = nn.Linear(width, 1)

    def forward(self, x):
        if self.kind == "注意力":
            h = self.block(self.embed(x.flatten(2).transpose(1, 2)) + self.pos)
        else:
            start = self.embed(x).relu()
            h = self.block(start)
            if self.kind == "残差":
                h = h + start
            h = h.relu().flatten(2).transpose(1, 2)
        return self.policy(h).squeeze(-1), self.value(h.mean(1)).tanh().squeeze(-1)


train_items = puzzles(64, 260, ("进攻",))
exam = puzzles(20, 261, ("进攻",), diagonal=True)
data = [(encode(b), one_hot(a), 1) for b, a in train_items]
plan = schedule(len(data), 80)
print("训练", len(data), "测试", len(exam))
```

```text
训练 64 测试 20
```

## 2. 做四种扰动

平移时只取不出界的局面。加一黑一白后重新检查裁判，保留唯一胜点未变的样本。

<p class="nb-label">In [11]</p>

```python
def probes():
    for b, a in exam:
        for label, k in (("旋转", 1), ("镜像", 4)):
            fn = lambda m: transform(m, k)
            yield label, b, remap(b, fn), fn(a), list(map(fn, range(81)))
        if all(m%9 < 8 for m in (*b.moves, a)):
            other = remap(b, lambda m: m+1)
            if answers(other)[1] == [a+1]:
                yield "右移", b, other, a+1, None
        other = Board.from_record(b.record())
        for m in other.legal_moves():
            if m != a:
                other.play(m)
                if other.turn == 1:
                    break
        if answers(other) == ("进攻", [a]):
            yield "加子", b, other, a, None
        # 合成换色输入。两种颜色同时取反，行动方也随之取反。
        swapped, actor = -torch.tensor(b.cells), -b.turn
        relative = torch.stack((swapped == actor, swapped == -actor)).float()
        assert torch.equal(relative, encode(b))


cases = list(probes())
labels = ("旋转", "镜像", "右移", "加子")
print("各组题数", [sum(row[0] == label for row in cases) for label in labels])
```

```text
各组题数 [20, 20, 13, 20]
```

## 3. 让分布也参加考试

总变差为零代表每个位置的概率都对齐。另记首选随棋盘一起变换的比例。

<p class="nb-label">In [12]</p>

```python
def evaluate(net):
    hits = {key: [] for key in labels}
    aligned, distance = [], []
    for label, b, other, answer, perm in cases:
        p, q = net.predict(b)[0], net.predict(other)[0]
        hits[label].append(best(q) == answer)
        if perm:
            aligned.append(perm[best(p)] == best(q))
            distance.append(sum(abs(p[i]-q[j]) for i, j in enumerate(perm))/2)
    return [accuracy(net, exam), mean(aligned), mean(distance)] + [mean(hits[k]) for k in labels]


report, timings, show_time = [], {}, False
for name in ("全连接", "卷积", "残差", "注意力"):
    stats, elapsed = [], []
    for seed in SEEDS:
        net = initialize(seed)
        if name != "全连接":
            net = Spatial(name)
        start = perf_counter()
        fit(net, data, plan)
        elapsed.append(perf_counter() - start)
        _ = net.eval()
        stats.append(evaluate(net))
    timings[name] = elapsed
    cols = list(zip(*stats))
    print(name, sum(x.numel() for x in net.parameters()), "斜线 / 同步 / 距离", *map(span, cols[:3]))
    print("旋转 / 镜像 / 右移 / 加子", *map(span, cols[3:]))
    if show_time:
        print("训练秒数", span(elapsed))
    report.append((name, mean(cols[0])))
chart = ("同批训练 · 斜线进攻题首选正确率", report)
```

```text
全连接 7922 斜线 / 同步 / 距离 0.050 [0.000, 0.100] 0.017 [0.000, 0.025] 0.632 [0.624, 0.643]
旋转 / 镜像 / 右移 / 加子 0.000 [0.000, 0.000] 0.033 [0.000, 0.050] 0.000 [0.000, 0.000] 0.000 [0.000, 0.000]
卷积 7662 斜线 / 同步 / 距离 0.000 [0.000, 0.000] 0.250 [0.200, 0.325] 0.465 [0.448, 0.475]
旋转 / 镜像 / 右移 / 加子 0.000 [0.000, 0.000] 0.000 [0.000, 0.000] 0.000 [0.000, 0.000] 0.000 [0.000, 0.000]
残差 7662 斜线 / 同步 / 距离 0.000 [0.000, 0.000] 0.267 [0.175, 0.350] 0.550 [0.491, 0.603]
旋转 / 镜像 / 右移 / 加子 0.000 [0.000, 0.000] 0.000 [0.000, 0.000] 0.000 [0.000, 0.000] 0.000 [0.000, 0.000]
注意力 7722 斜线 / 同步 / 距离 0.050 [0.050, 0.050] 0.000 [0.000, 0.000] 0.630 [0.626, 0.636]
旋转 / 镜像 / 右移 / 加子 0.000 [0.000, 0.000] 0.000 [0.000, 0.000] 0.000 [0.000, 0.000] 0.050 [0.050, 0.050]
```

[返回正文](/tinyzero/inductive-bias) · [全书目录](/tinyzero/)
