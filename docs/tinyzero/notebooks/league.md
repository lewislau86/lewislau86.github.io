---
title: "TinyZero 第 31 章 · 和过去的自己打一场联赛（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/league) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/league.ipynb) · <a href="/tinyzero/notebooks/league.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/league.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/league.ipynb)

点「打开实验室」编辑并下载副本。运行请用 Colab 或装有 PyTorch 的本地 Jupyter。
:::

# TinyZero 第 31 章 · 和过去的自己打一场联赛

[返回正文](/tinyzero/league) · Python 3.10+ 和 PyTorch，CPU 即可。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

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

::: details 项目源码 · practice.py

<p class="nb-label">In [8]</p>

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

::: details 项目源码 · contest.py

<p class="nb-label">In [9]</p>

```python
"""换色对局、对手采样与更新。训练和评测使用独立的开局。"""

from random import Random
from statistics import mean

DEV = ("E5 E4 D6 G4", "C3 C4 E4 C5", "G3 C4 F6 H4", "B6 C8 D5 D7",
       "H2 G3 D2 C5", "E2 C6 D4 B2", "C2 B7 C3 G7", "D3 H6 C4 A6")
FINAL = ("B2 F5 D6 G4", "E6 C6 E4 D4", "F3 H3 E4 C6", "F7 D3 D4 B3")


def paired(model, opponent, openings):
    results = []
    for record in openings:
        scores = [duel(model, lambda b: best(opponent.predict(b)[0]), record, side)[0]
                  for side in (1, -1)]
        results.append([(1+s)/2 for s in scores])
    return results


def lower_bound(pairs):
    rng = Random(77)
    points = [mean(pair) for pair in pairs]
    draws = [mean(rng.choices(points, k=len(points))) for _ in range(1000)]
    return sorted(draws)[24]


def rate(pairs):
    return mean(map(mean, pairs))


def check_openings(records):
    keys = {canonical(Board.from_record(s)) for s in DEV + FINAL}
    assert len(keys) == len(DEV + FINAL)
    for record in records:
        head = " ".join(record.split()[:4])
        assert canonical(Board.from_record(head)) not in keys


def spar(model, rival, side, seed, budget=6):
    """rival 为另一个网络或规则玩家。None 表示共享权重。"""
    b, rng, pending = Board(), Random(seed), []
    while b.result is None:
        actor = model if b.turn == side or rival is None else rival
        if hasattr(actor, "predict"):
            pi = visits(search(b, budget, actor.predict, seed=rng.randrange(2**31)))
            pending.append((b.turn, encode(b), pi))
            a = rng.choices(range(81), weights=pi)[0]
        else:
            a = actor.choose(b)
        b.play(a)
    check_openings([b.record()])
    return b, [(color, (x, pi, color*b.result)) for color, x, pi in pending]
```

:::

## 1. 冻结三代和规则玩家

同一训练种子的第一轮和第二轮各自从相同起点重放。每对都交换颜色。

<p class="nb-label">In [10]</p>

```python
from itertools import combinations, permutations
from statistics import mean

names = ("初始", "一轮", "两轮", "规则")


def matches(seed):
    first, _ = train(seed, rounds=1)
    second, history = train(seed)
    check_openings([r for records, *_ in history for r in records])
    players = [initialize(seed), first, second]
    log = []
    for i, j in combinations(range(4), 2):
        for k, opening in enumerate(DEV):
            for side in (1, -1):
                rival = RulePlayer(100+k).choose if j == 3 else lambda b: best(players[j].predict(b)[0])
                z, record = duel(players[i], rival, opening, side)
                log.append((i, j, side, z, record))
    return log


tables = [matches(seed) for seed in SEEDS]
print("每个种子对局数", len(tables[0]))
```

```text
每个种子对局数 96
```

## 2. 看矩阵，再寻找三角形

只要三条边都严格超过一半，就保留一条循环。计分从行玩家看。

<p class="nb-label">In [11]</p>

```python
def matrix(log):
    scores = [[0.5]*4 for _ in names]
    for i, j in combinations(range(4), 2):
        outcomes = [z for a, b, _, z, _ in log if (i, j) == (a, b)]
        scores[i][j] = (1+mean(outcomes))/2
        scores[j][i] = 1-scores[i][j]
        if log is tables[0]:
            print(names[i], names[j], "胜和负", *[outcomes.count(z) for z in (1, 0, -1)])
    return scores


matrices = list(map(matrix, tables))
for i, j in combinations(range(4), 2):
    print(names[i], "对", names[j], span(m[i][j] for m in matrices))
for seed, m in zip(SEEDS, matrices):
    cycles = [(i, j, k) for i, j, k in permutations(range(4), 3)
              if i == min(i, j, k) and min(m[i][j], m[j][k], m[k][i]) > 0.5]
    print(seed, "循环", cycles)
```

```text
初始 一轮 胜和负 10 0 6
初始 两轮 胜和负 9 0 7
初始 规则 胜和负 0 0 16
一轮 两轮 胜和负 7 0 9
一轮 规则 胜和负 0 0 16
两轮 规则 胜和负 0 0 16
初始 对 一轮 0.688 [0.562, 0.875]
初始 对 两轮 0.625 [0.562, 0.750]
初始 对 规则 0.000 [0.000, 0.000]
一轮 对 两轮 0.438 [0.375, 0.500]
一轮 对 规则 0.000 [0.000, 0.000]
两轮 对 规则 0.000 [0.000, 0.000]
7 循环 []
17 循环 []
27 循环 []
```

## 3. 同样的棋谱倒着结算

所有棋手从 1500 分起步，K 固定为 16，检查总分守恒。

<p class="nb-label">In [12]</p>

```python
def elo(log):
    rating = [1500.]*4
    for i, j, _, z, _ in log:
        expected = 1/(1+10**((rating[j]-rating[i])/400))
        delta = 16*((z+1)/2-expected)
        rating[i] += delta
        rating[j] -= delta
    assert abs(sum(rating)-6000) < 1e-7
    return rating


for i, name in enumerate(names):
    print(name, "正序", span(elo(log)[i] for log in tables), "逆序", span(elo(log[::-1])[i] for log in tables))
chart = ("三组初始化 · 按行读取平均得分率",
         [[mean(m[i][j] for m in matrices) for j in range(4)] for i in range(4)])
```

```text
初始 正序 1443.797 [1428.643, 1454.143] 逆序 1481.436 [1459.839, 1506.966]
一轮 正序 1400.725 [1375.356, 1421.174] 逆序 1388.568 [1342.647, 1420.481]
两轮 正序 1435.277 [1410.815, 1449.787] 逆序 1409.014 [1381.033, 1429.405]
规则 正序 1720.201 [1719.406, 1720.714] 逆序 1720.982 [1720.982, 1720.982]
```

[返回正文](/tinyzero/league) · [全书目录](/tinyzero/)
