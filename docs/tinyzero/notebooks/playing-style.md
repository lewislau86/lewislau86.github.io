---
title: "TinyZero 第 30 章 · 陪练能改变棋风吗（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/playing-style) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/playing-style.ipynb) · <a href="/tinyzero/notebooks/playing-style.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/playing-style.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/playing-style.ipynb)

点「打开实验室」编辑并下载副本。运行请用 Colab 或装有 PyTorch 的本地 Jupyter。
:::

# TinyZero 第 30 章 · 陪练能改变棋风吗

[返回正文](/tinyzero/playing-style) · Python 3.10+ 和 PyTorch，CPU 即可。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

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

::: details 项目源码 · contest.py

<p class="nb-label">In [10]</p>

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

## 1. 先规定怎样观察棋风

开局偏好用空盘中央九格的概率质量。攻防统计只看确实存在选择的题。

<p class="nb-label">In [11]</p>

```python
from copy import deepcopy
from statistics import mean

attack = puzzles(24, 301, ("进攻",))
block = puzzles(24, 302, ("防守",))
race = puzzles(24, 303, ("冲突",))
center = [r*9+c for r in (3, 4, 5) for c in (3, 4, 5)]


def habits(net):
    p = net.predict(Board())[0]
    return [sum(p[a] for a in center), 1-accuracy(net, attack),
            1-accuracy(net, block), accuracy(net, race)]


print("中心点数", len(center), "每类机会", len(attack))
```

```text
中心点数 9 每类机会 24
```

## 2. 换陪练，保留训练预算

自弈组也只保留学习方的回合。历史陪练始终是初始版本。

<p class="nb-label">In [12]</p>

```python
def coach(seed, kind):
    net = initialize(seed)
    past = deepcopy(net)
    for t in range(2):
        pool = []
        for j, side in enumerate((1, -1)):
            opponent = {"自己": None, "历史": past, "规则": RulePlayer(300+j)}
            who = ("自己", "规则", "历史", "规则")[2*t+j] if kind == "混合" else kind
            _, rows = spar(net, opponent[who], side, 310+t*2+j)
            pool.extend(row for color, row in rows if color == side)
        fit(net, pool, schedule(len(pool), 12))
    return net


print("每组训练 4 局，更新 24 次")
```

```text
每组训练 4 局，更新 24 次
```

## 3. 见一个没陪练过的对手

种子 97 的冻结网络与四个开局都不参与训练。

<p class="nb-label">In [13]</p>

```python
stranger = initialize(97)
report = []
for name in ("自己", "规则", "历史", "混合"):
    nets = [coach(seed, name) for seed in SEEDS]
    stats = list(zip(*(habits(net) for net in nets)))
    scores = [rate(paired(net, stranger, FINAL)) for net in nets]
    print(name, "中心 / 漏胜 / 漏防 / 抢胜", *map(span, stats))
    print("陌生对手", span(scores))
    report.append((name, mean(scores)))
chart = ("四种陪练 · 对陌生网络的换色得分率", report)
```

```text
自己 中心 / 漏胜 / 漏防 / 抢胜 0.112 [0.109, 0.116] 1.000 [1.000, 1.000] 1.000 [1.000, 1.000] 0.028 [0.000, 0.083]
陌生对手 0.458 [0.250, 0.625]
规则 中心 / 漏胜 / 漏防 / 抢胜 0.110 [0.100, 0.118] 0.986 [0.958, 1.000] 0.986 [0.958, 1.000] 0.000 [0.000, 0.000]
陌生对手 0.750 [0.500, 0.875]
历史 中心 / 漏胜 / 漏防 / 抢胜 0.112 [0.110, 0.114] 0.944 [0.875, 1.000] 0.972 [0.958, 1.000] 0.014 [0.000, 0.042]
陌生对手 0.375 [0.250, 0.500]
混合 中心 / 漏胜 / 漏防 / 抢胜 0.111 [0.106, 0.115] 0.986 [0.958, 1.000] 1.000 [1.000, 1.000] 0.028 [0.000, 0.083]
陌生对手 0.708 [0.500, 1.000]
```

[返回正文](/tinyzero/playing-style) · [全书目录](/tinyzero/)
