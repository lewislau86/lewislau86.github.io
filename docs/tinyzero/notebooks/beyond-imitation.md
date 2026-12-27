---
title: "TinyZero 第 28 章 · 从模仿人类到超越人类（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/beyond-imitation) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/beyond-imitation.ipynb) · <a href="/tinyzero/notebooks/beyond-imitation.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/beyond-imitation.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/beyond-imitation.ipynb)

点「打开实验室」编辑并下载副本。运行请用 Colab 或装有 PyTorch 的本地 Jupyter。
:::

# TinyZero 第 28 章 · 从模仿人类到超越人类

[返回正文](/tinyzero/beyond-imitation) · Python 3.10+ 和 PyTorch，CPU 即可。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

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

::: details 项目源码 · human_data.py

<p class="nb-label">In [8]</p>

```python
"""第 27 章离线数据，由 scripts/prepare-tinyzero-human-games.py 生成。

Gomoku Party (CC0-1.0) https://gomokuparty.com/database/
归档月份、真人整盘、Rapfi 250615 逐手建议（11 月留出，未标注）。
"""

FIRST_SGF = '(;FF[4]GM[4]CA[UTF-8]AP[GomokuParty:2.0]SZ[15]RU[Gomoku Freestyle]GN[ce7142ab-7a5c-44d9-8c69-d75e847c12cf]PC[https://gomokuparty.com]DT[2026-08-21]PB[Black]PW[White]BR[1231 Elo]WR[1169 Elo]RE[B+]SO[https://gomokuparty.com/database/]CP[CC0-1.0]XGP[gomoku-party-sgf-2]XR[FREESTYLE]XM[RANKED]XRT[rated]XMC[25]XST[2026-08-21T19:20:38.769395Z]XET[2026-08-21T19:22:32.170881Z]XER[FIVE_IN_ROW]XTC[PER_MOVE][60][0];B[hh];W[ii];B[hi];W[hj];B[jh];W[ih];B[ij];W[jk];B[ig];W[kh];B[jf];W[gi];B[ke];W[ld];B[hf];W[ki];B[ge];W[fd];B[jg];W[ji];B[hg];W[he];B[gg];W[lg];B[fg])'

GAMES = (
    ("2026-08", "E5 F6 E6 E7 G5 F5 F7 G8 F4 H5 G3 D6 H2 I1 E3 H6 D2 C1 G4 G6 E4 E2 D4 I4 C4",
     "E5 D4 E4 E7 G5 F5 F4 D5 F4 E3 E3 H2 E4 I1 E4 D2 E2 C1 G2 G2 E4 E2 D4 H4 C4"),
    ("2026-08", "E6 F7 D7 F5 F6 D6 E5 E7 D4 G7 C3 B2 C5 H7 I7 G6 E4 H5 E3 E2 B6 F2 A7",
     "E5 E4 E7 F5 F6 G6 E5 E4 G7 G7 E4 B2 C5 E3 I7 E4 E4 E3 E3 E2 F2 F2 A7"),
    ("2026-08", "D6 D5 E5 C4 E6 D4 E3 E4 F4 B4 A3 C7 A4 G5 G3 H2 C6 F6 H3 F3 D7 B5 A6 G2 B6",
     "E5 E5 E5 C7 E6 E4 F4 E4 F4 C7 A4 A4 A4 C6 G3 H2 C6 B6 A6 F3 A6 G2 A6 B6 B6"),
    ("2026-09", "E5 F5 F6 E6 G7 D4 H8 I9 G9 I7 F8 I8 I6 G8 E9 F7 H6 H9 I5",
     "E5 D4 F4 D4 G7 D4 G4 I9 G4 G4 G4 G4 G4 E4 D6 D5 D5 I5 I5"),
    ("2026-09", "E5 D4 F4 D6 F5 D5 D3 F6 E4 G6 E6 D7 D8 E3 E8 E7 F8 C8 G4 H4 H6 G5 G7 I3",
     "E5 D4 E4 D6 D5 D5 D3 E6 E4 G6 E6 E7 D8 E7 G5 E7 F8 G8 F3 C5 C5 C5 I3 I3"),
    ("2026-09", "E5 D6 D4 F6 C6 C4 E6 G4 F3 G5 E4 E7 D5 B6 G2",
     "E5 D4 D5 F6 E6 D5 D5 E7 E4 E7 E4 G2 D5 G2 G2"),
    ("2026-09", "E5 D4 E4 E6 D5 B6 C5 B5 C6 B7 F5 G5 F3 G2 F4 B4 B3 B8",
     "E5 D4 E4 E3 D5 F5 C6 F5 C6 B7 B8 G5 B8 G2 B8 B4 B8 B8"),
    ("2026-09", "E5 F4 F5 F6 G5 D5 G4 H5 D6 E6 G6 G3 E4 G7 H7 D7 I8",
     "E5 D4 E4 G5 D5 D5 E4 E6 G6 E6 G6 G7 G8 D3 D3 I8 D3"),
    ("2026-09", "E5 H6 E6 E7 F6 D6 D7 C8 G7 D4 F4 H8 F5 G4 F7 F8 F3",
     "E5 D4 E6 E7 D6 D6 F5 F5 G7 D4 F5 F5 F5 F3 F3 F8 F3"),
    ("2026-09", "E5 C5 D5 D6 E4 C6 F6 E6 F5 D4 B6 G5 G6 D3 F4 H7 F7 F9 F3",
     "E5 D4 E4 C4 E7 E3 F5 E7 D4 E7 E3 C4 G6 D3 F7 F3 F3 F8 F3"),
    ("2026-09", "E5 F4 F5 F6 E6 D7 G4 H3 D4 F3 C3 F7 D5 G5 E4 E7 C5 B5 E3 B6 E2",
     "E5 D4 E4 G5 D5 G5 E4 D5 D5 G5 G5 E3 E7 C5 C5 E3 E3 B5 E3 E2 E2"),
    ("2026-09", "E5 E6 F5 F6 D6 C7 F4 G3 D4 D5 F7 C5 E4 G4 C4 B4 E3 E2 G6 D3 F3 H7 G5 G2 H6 H5 D2",
     "E5 D4 D6 D5 D6 D5 G5 D5 G5 D5 E4 C4 C4 C4 C4 B4 G5 G6 G6 H7 G5 G5 G5 D2 D2 I7 D2"),
    ("2026-09", "E5 E4 F4 D5 D6 C7 C6 E6 B6 A6 D7 E7 F3 F6 F7 F8 E8 D4 C4 C5 B5 F9 A4",
     "E5 D4 D4 D6 F3 G3 F3 E6 C4 F5 C4 C4 F7 C4 G3 G6 G3 B5 B5 B5 B5 F9 A4"),
    ("2026-09", "E4 E5 D6 D5 F5 F6 G7 F7 E6 D7 C6 B6 C5 B5 C7 C8 E7 F8 F9 G6 B7 B8 G5 G4 H6 F4 B4 C4 A3",
     "E5 E6 D5 D4 C5 G6 G6 D3 D3 C5 G6 G6 D3 E7 D3 C4 B4 B4 B4 B4 B4 C4 B4 E8 B4 E8 H5 A3 A3"),
    ("2026-09", "E5 D5 D6 E6 C4 C6 D4 E4 B7 C7 D7 E7 E8 C8 C9 D8 D3 B8 F6 F5 C3 G7 B2",
     "E5 D4 D4 F4 C7 F4 E4 F4 F3 F5 C3 F6 C3 F6 F3 F6 F4 F3 F3 C3 C3 G7 B2"),
    ("2026-09", "E5 D6 F6 D4 D5 F5 E6 E4 F4 D7 E7 C3 C5 D3 C2 E8 F7 C4 B4 B5 E2 E3 F3 C6 F9 A4",
     "E5 D4 D5 D4 D5 C5 E4 E7 C4 D3 G6 D3 C4 D3 G6 C4 G5 C4 B5 B5 G8 C6 G8 C6 F9 A4"),
    ("2026-09", "E5 D5 E6 E4 F5 F4 F6 F7 D6 D7 G6 C6 H6",
     "E5 D4 D4 E4 C6 G4 D4 C6 G4 C6 C6 H6 H6"),
    ("2026-09", "E5 E6 F5 F6 G5 H5 D5 C5 D6 C6 D7 D4 C7 B8 D8 D9 E9 B6 F4 G3 E3 E4 H6 I7 D2",
     "E5 D4 D6 D5 D6 D5 G6 C5 D6 D4 D4 D4 D8 F4 F4 D9 F4 F4 E3 G3 E3 H6 D2 I7 D2"),
    ("2026-09", "E4 E5 D4 F5 C4 F4 D5 D6 C7 C6 G3 C5 E7 D7 D8 B3 B4 A4 F3 B5 A5 E8",
     "E5 E6 D5 F4 D5 F4 D5 F3 G3 C6 B4 F6 B4 F6 E6 E6 A4 A4 E6 E6 E8 E8"),
    ("2026-09", "E5 F5 F6 E6 D7 D6 C6 E7 E8 F9 D5 C5 C4 F8 B4 G9",
     "E5 D4 F4 D4 G7 D4 G7 D4 C5 B5 C5 C5 F8 B4 G9 G9"),
    ("2026-09", "E5 E6 E7 F6 D6 F5 D7 F7 F4 C7 F8 C5 C6 D8 E9 E8 D9 G6 D5 E4 H7 D4 B6 A6 G7 H6 H5 I6",
     "E5 D4 D6 D5 D6 F5 F4 F7 F4 G3 D5 C5 G3 G6 D5 G6 D5 G6 D5 H5 D3 H5 H6 G4 C9 G3 I6 I6"),
    ("2026-09", "E5 E6 E4 D7 D4 D5 F6 G7 D6 F4 C8 F5 E7 G4 H3 G5 E3 E2 C3 B2 C5 C4 F2 B6 G1",
     "E5 D4 D6 D6 F5 F5 F6 G7 F4 F7 E7 F7 C4 G4 H3 G5 G6 G6 G8 B2 G6 G6 F2 G1 G1"),
    ("2026-09", "E5 F5 E6 E7 D6 F6 F7 D7 C7 D8 F4 G3 B8",
     "E5 D4 F4 E4 F6 F6 F4 D8 D5 F4 F4 G3 B8"),
    ("2026-09", "E5 F4 E7 E6 F6 F5 E8 F7 D8 G5 H6 G6 G7 G8 H8 D4 I9",
     "E5 D4 E4 E4 F6 G5 D4 D4 D4 G5 C8 D5 G7 D4 D4 I9 I9"),
    ("2026-09", "E5 E4 F6 D5 D4 C3 E3 C5 F4 F3 G2 C4 C6 D6 G5 B4 D2 C1 H6",
     "E5 D4 D4 D4 F4 C3 F3 C5 C6 C6 C6 C6 C6 E6 G5 H6 D2 H6 H6"),
    ("2026-09", "D4 E5 E4 C4 F3 D5 C5 E3 F5 F4 H7 D6 G6 C7 D3",
     "E5 E5 E4 F4 D5 D5 F5 F2 E6 F4 D3 G6 G6 I8 D3"),
    ("2026-09", "F5 D3 E6 D6 D7 C8 D5 E5 C4 F7 C6 C7 B8 F6 E8 D4 B5 A4 F9",
     "E5 D5 E6 D7 D5 G4 F7 E5 F4 F7 F4 F4 F4 F3 D4 B5 B5 F9 F9"),
    ("2026-09", "E5 E4 F5 D5 G4 E6 D6 C6 F3 C4 B3 C5 C7 E3 F4 C9 B8",
     "E5 D4 D4 D5 F3 E6 G5 F7 F3 F7 F7 F4 C7 F4 F4 G3 G3"),
    ("2026-09", "E5 E4 F6 D4 F4 F5 G5 C2 D3 F2 F3 E3 C5 D5 C6 D6 D8 E7 E9 C7 C4 E6 D7 E2 E1 D2 F7 B2",
     "E5 D4 D4 D4 F4 F5 D6 D6 D3 E7 G3 E3 C5 E2 D6 D6 D8 E7 C4 E2 G7 E2 E2 E2 D2 D2 G2 B2"),
    ("2026-09", "E5 D6 E6 F6 E7 E4 E8 E9 F7 G8 D7 F5 F4 G3 G7 C7 H7",
     "E5 D4 D5 E7 E4 E4 D5 E9 D7 F5 F5 C7 C7 G7 C7 H7 H7"),
    ("2026-09", "E4 F4 E5 D5 E6 F5 E7 E8 E3",
     "E5 E6 F5 E3 E3 E3 E3 E8 E3"),
    ("2026-09", "E5 D5 D6 E6 E7 F4 F6 G7 F5 F7 G6 F8 D7 G8 C4 H9",
     "E5 D4 D4 F4 C7 C4 F7 F7 C5 C4 C4 C4 C4 C4 H9 H9"),
    ("2026-09", "E5 E6 D6 C7 E7 D7 F8 C5 F4 F7 F6 D4 D5 F5 C8 C6 E8 G6 D8 G8 B8",
     "E5 D4 D6 D5 D5 C5 F5 C5 F5 C8 C4 C4 G5 C8 C8 G4 D8 D8 D8 G8 B8"),
    ("2026-09", "E5 F6 E6 E7 D6 F4 F7 G5 F5 D8 D9 H4",
     "E5 D4 E4 E7 G5 F5 D5 D5 D8 H4 H4 H4"),
    ("2026-09", "E5 D4 F6 G7 D6 E6 E7 F5 D8 C9 D7 D5 C7 B7 B8 F4 A9",
     "E5 D4 E4 F4 F5 F4 F5 G5 C5 G5 F4 F4 C7 F4 F4 F4 A9"),
    ("2026-09", "E5 E4 D6 C7 F6 E6 G7 H8 D7 D5 E7 F7 G8 G6 E8 F8 D8 F5 G5 H7 C9",
     "E5 D4 D4 F4 D5 D4 E7 D4 D4 D5 F7 C6 C4 C4 C5 C4 C6 G5 G5 H4 H4"),
    ("2026-09", "E5 D5 D6 C7 F6 E6 G7 D4 E7 D8 F8 C5 E9 H6 B6 C6 C8 F7 E8 C4 C3 B3",
     "E5 D4 D4 F4 E6 E6 G7 D4 F7 C4 F7 C5 F7 C4 F7 C4 C4 C4 C4 C4 G8 B3"),
    ("2026-09", "E5 E4 D6 C7 D5 E6 D4 D7 F5 C5 C8 C6 C4 D8 B7 E9 B6 B5 E7 E8 A4 F9",
     "E5 D4 D4 F4 D5 F5 D4 D7 F6 C5 C3 C3 D3 E7 F4 G5 C3 B5 F9 E8 F9 F9"),
    ("2026-09", "E5 D5 F6 F5 D6 E6 E7 D7 C8 F8 G7 F7 H8 E4 D4",
     "E5 D4 D4 E4 E6 E6 C7 D7 G4 F7 F4 H8 D4 I9 D4"),
    ("2026-09", "E5 E6 D6 F4 F6 D4 E7 E8 F8 C5 D8 G5 C7 E3 B6 D2 H6 C1",
     "E5 D4 D6 D5 D4 D4 E7 C4 C5 C5 G5 G5 E3 E3 B8 D2 H6 C1"),
    ("2026-09", "E5 E6 D6 D5 D7 F7 C4 F6 C7 B7 F4 B8 G3",
     "E5 D4 D6 D5 D4 F4 C4 F4 F4 F4 F4 G3 G3"),
    ("2026-09", "E5 F4 F6 D4 D6 E7 F5 G5 E6 G6 F3 E4 G4 D7 C7 H5 C6 B6 F7 B8 C8 C5 E3 D5 D3 G3 H3 H4 I2",
     "E5 D4 E4 D4 E4 E6 E4 E4 E6 C6 G4 G4 G4 D7 C7 C4 C6 B6 E3 C4 C4 C5 E3 G3 H3 G3 B4 I2 I2"),
    ("2026-09", "E4 E5 D5 C6 F5 D4 D3 C2 E6 C4 C5 F4 D6 F6 G6 C3 H7",
     "E5 E6 D5 D4 D4 G6 F6 G6 F6 C4 G6 D6 G4 F6 C3 H7 H7"),
    ("2026-09", "E4 G4 D5 F3 F5 F6 G6 H7 E6 F7 H5 G7 E7 E5 G5 D4 F4 H8",
     "E5 E6 E5 F3 E5 E2 D3 D3 D3 E5 E5 E5 E5 E5 D4 D4 H8 C3"),
    ("2026-09", "E5 E4 D5 C5 F5 G5 E6 D7 G4 F6 E7 E8 D4 F4 D6 D3 C6 C7 E3 F7 F3 G3 H3 H5 I2",
     "E5 D4 D4 F5 D4 D4 D4 C4 F7 C4 E7 C4 F7 C6 F7 D2 F7 E3 G8 F7 H5 H5 G6 I2 I2"),
    ("2026-09", "E5 E6 D5 F5 C5 C6 D6 D7 C8 E8 B5 C7 A5",
     "E5 D4 D6 F5 D7 F6 D4 D7 G4 F4 B5 A5 A5"),
    ("2026-09", "E5 E6 D6 C7 F6 D7 E7 F7 G7 D4 C5 B4 D5 B5 C6 B6 B7 E4 A4 A8 C8 A6 B8 D8 E8 E9 F9 A5",
     "E5 D4 D6 D5 D5 D4 F5 C5 C5 D4 G5 F8 G5 F5 G5 F5 G5 B2 G5 F4 G5 F5 G5 G5 F4 F5 A5 A5"),
    ("2026-09", "E5 D5 C5 E4 C6 F3 D6 G4 E6 F6 E7 H5 F8 B4 G9",
     "E5 D4 D4 E4 D4 C4 D6 F4 C7 F6 C7 B4 B4 G9 G9"),
    ("2026-09", "E5 E6 D6 D7 F5 F7 D5 C5 E7 F8 F6 C6 E8 D8 C7 B8 D4 C8 G7 H8 C3",
     "E5 D4 D6 D5 F5 D5 C7 G5 F4 C7 F4 G5 G5 G5 C7 F4 D4 C3 C3 H8 C3"),
    ("2026-09", "E5 D6 D5 F5 E6 C4 E7 E4 E9 E8 D8 G6 D3 F7 H5 F4 F6 D4 G4 B4",
     "E5 D4 D5 C5 E6 E4 E7 E4 D4 E8 D4 D4 H7 H7 H5 F4 F3 D4 G4 B4"),
    ("2026-09", "E5 F6 E6 E7 G5 F5 F4 D6 C5 D7 E3 H6 E4 E2 G4 H4 D4 C4 F2 G1 B6",
     "E5 D4 E4 E7 G5 F5 F4 D6 E3 E3 E3 D2 E4 E2 D4 D4 D4 C4 F2 G1 B6"),
    ("2026-09", "D4 E5 D3 E4 D5 E3 D2 E2 D6",
     "E5 E5 E4 D5 E3 D6 D2 D6 D1"),
    ("2026-09", "F4 G3 G4 F3 E3 E4 D5 D3 G5 D2 H6 I7 F5 C5 H5 E5 H3 H4 E6 D7 I2",
     "E5 E5 E4 E4 E3 E4 D5 G5 G5 H6 G6 I7 F5 H5 H5 E5 E6 H2 E6 I2 I2"),
    ("2026-09", "D7 E7 E8 F8 B6 D6 D8 E6 G9 F6 G6 C6 E9 G8 G7 B5 G4 C5 E5 B4",
     "E5 E5 D6 F6 D6 F6 C5 C5 C5 E5 G6 E5 C5 E5 F9 F7 F9 F7 B4 B4"),
    ("2026-09", "E5 D6 D5 E6 C5 F5 D7 F6 C6 F7 B5 A5 E8 F8 F9",
     "E5 D4 D5 C5 F6 F5 F6 C6 C6 A5 B5 A5 E8 F9 A4"),
    ("2026-09", "E5 D4 E4 E3 C5 D5 D6 F4 G5 F5 F6 E6 C4 D7 C8 C7 E7 F8 D8 C9 H4",
     "E5 D4 E4 E3 C5 D5 D6 F4 E7 E7 E7 E7 E7 G4 C8 E7 E7 H3 H4 H4 H4"),
    ("2026-09", "E5 D5 D4 F6 E4 C4 E6 E7 F4 G5 H4 G4 G3 D6 I5 F2 H3 F8 G9 F7 F9 D7 G7 D8 D9 C9",
     "E5 D4 D4 F6 F4 E6 E6 E7 E3 G5 H4 G4 E3 D6 C5 E2 C5 D8 E3 D8 E3 D8 E3 D8 D9 C9"),
    ("2026-09", "E6 D7 F7 G8 D5 C4 E4 C6 F5 D3 E5 C5 G5 H5 E3 E7 E2",
     "E5 E4 D6 D5 F6 G5 E5 C6 F5 E8 E5 E3 E3 H5 E3 E7 E2"),
    ("2026-09", "E5 D4 E6 E4 F4 D6 D5 C5 B4 C4 C3 B6 E3 D3 D2 A5 G5 H6 C1",
     "E5 D4 E4 E4 F4 D6 D5 C5 C4 F7 F5 F5 E3 G5 G5 G5 G5 H6 C1"),
    ("2026-09", "E5 E4 F4 D6 D4 F6 E6 E7 C5 B6 E3 D2 D5 F5 D3 C3 E1 F2 G3 A5 B4 D8 C7 G5 C9 H4",
     "E5 D4 D4 D6 F6 F6 E3 D5 C5 G5 G5 G5 F2 F5 C4 F7 C4 F7 B5 E2 F3 E2 G5 G5 H4 H4"),
    ("2026-09", "D4 E5 E6 D5 C5 B6 F5 D7 D6 B4 B7 F6 G7 E3 E4 F4 G6 D3 C3 E7 F7 G5 D8 H4 I3 H6 I7 H7 D2 H5 H8 H3",
     "E5 E5 E4 D6 C5 E3 D6 D7 E4 E7 F6 G6 E4 G4 E4 D3 D3 D3 H7 G5 G5 G5 I8 D2 I3 D2 I7 D2 D2 H5 H8 H3"),
    ("2026-09", "E5 F6 F4 D6 G4 E4 E3 G5 H5 E7 D8 F8 G9 G6 H6 C6 E6 F9 F7 C5 B4 C7 C4 D7 D5 E8 C3 C1 G8",
     "E5 D4 E4 D6 E6 D5 G5 G5 C5 E6 D8 E6 C5 E6 E6 F5 E6 C5 F5 F5 B4 F5 C8 D5 D5 G8 B3 B5 B3"),
    ("2026-09", "E4 E5 D4 C4 D5 C6 D6 D7 C5 D3 B5 A5 B6 E7 E3 F2 A7",
     "E5 E6 D5 F4 D5 D6 D3 D3 D3 B5 E3 E7 E3 E3 E3 F2 A7"),
    ("2026-09", "E5 E6 D5 C6 F5 G5 D6 C5 C4 B3 D4 D7 B5 D3 C3 F6 E7 B2 H4 G4 F4 E4 G3 H2 C7",
     "E5 D4 D6 F5 D6 C5 D6 D4 C7 D4 F4 D3 F4 D3 F4 F6 F4 F4 F4 F4 G3 G3 G3 H2 C7"),
    ("2026-09", "E5 D5 E6 E4 F6 D4 C4 E7 F4 D6 D7 F5 G3 H2 D3 B5 G6 H6 G5 G4 E3 D2 G7 F3 H4 I3 G2 G8 C6 C5 A5 F8 G9 B4",
     "E5 D4 D4 E4 C6 D4 D6 C6 D6 D6 D7 C5 D3 D3 G6 C5 F3 C5 G4 G4 F3 F3 F3 F3 G2 G2 G2 B7 C5 C5 B4 B4 G9 B4"),
    ("2026-09", "D5 E5 F5 E4 E6 G4 F4 D7 D6 D4 C4 F7 E7 C5 E3 B3 B4 B5 B6 A7 C6 F6 A6",
     "E5 E4 E4 D4 E6 C4 F7 F6 F7 F6 F6 F7 F6 F6 F6 F6 F6 F6 F6 F6 C6 F6 A6"),
    ("2026-09", "E5 F5 F4 E4 F6 E6 D4 C3 G3 D6 G7 H8 H2 I1 G5 G6 G4 D3 H7 C2",
     "E5 D4 F4 D6 G3 D4 G3 C3 G3 D6 E3 H8 E3 I1 E3 G4 D3 D3 H7 C2"),
    ("2026-09", "E5 D5 E4 E6 F6 D4 F7 F8 E7 D7 C6 D6 G7 D8",
     "E5 D4 D4 E6 C4 D4 D6 F5 D6 D7 D6 D6 D8 D3"),
    ("2026-09", "E5 F5 D5 C5 D4 C3 D6 D7 E4 F4 C6 F3 F6 B7 C7 G7 E6 G6 B6",
     "E5 D4 F4 E4 D4 D6 D3 D3 F4 E6 E6 F3 F2 E6 E6 E6 E6 G6 B6"),
    ("2026-09", "E5 F5 D5 C5 E4 E6 C6 D6 F3 G2 B7",
     "E5 D4 F4 E4 D4 E6 F3 F3 F3 G2 B7"),
    ("2026-09", "E5 F5 D5 D6 C5 C4 D4 B5 E3 F2 E4 B6 C6 F3 F6 E6 C3 B2 G7",
     "E5 D4 F4 E4 E6 E6 E4 F6 F6 F2 B6 E2 E2 E2 E2 F1 C3 G7 G7"),
    ("2026-09", "E5 D4 C4 C5 D5 F5 E3 E4 F4 D2 D6 C7 E6 F7 D3 E2 F2 G5 H5 G3 F3 C3 B3 B4 A2",
     "E5 D4 E4 D5 E3 E6 E3 E6 D3 G6 D6 G3 G3 F7 G6 C3 G3 F3 G3 C3 B3 A2 B3 A2 A2"),
    ("2026-09", "E5 E4 F4 G3 F3 G2 F2 F5 G4 D6 G6 G5 H5 E3 E2 H6 H4 D3 D5 D2 D1",
     "E5 D4 D4 D6 F5 F5 F5 F5 G6 G6 D3 D4 E2 E2 E2 I6 D1 I6 D1 D1 D1"),
    ("2026-09", "E4 E5 F4 D4 C3 D5 E3 D3 D2 D6 D7 F5 G6 G4 G5 C1 H6",
     "E5 E6 D5 D4 F6 D5 F5 D3 D6 H6 D7 G5 G5 C5 G5 H6 H6"),
    ("2026-09", "E5 F5 E6 E4 F6 G6 H7 D3 C2 D4 D6 C4 F4 B4 A4 B5 C7 G3 B8",
     "E5 D4 F4 E4 G6 G6 D3 G7 C2 D4 E7 G3 F4 G3 A4 G3 G3 G3 B8"),
    ("2026-09", "E5 F4 E4 E3 D5 F3 E6 F5 F6 D4 F2 D2 G5 E7 G6 D6 F7 C4 H5 E8 G8 H9 G7 G9 G4",
     "E5 D4 E4 E3 G5 C5 E6 G5 F6 G5 C5 D3 H6 E7 G6 D6 G8 G8 G8 E8 G8 H9 G7 G9 G4"),
    ("2026-09", "E5 D5 F4 D6 E4 D4 D3 F5 E3 D7 D8 E6 G4 C8 B9 G5 E2 E1 F1 C4 F3 F7 G9 G8",
     "E5 D4 D4 E6 D4 E6 D3 E6 E3 E6 D8 E6 G4 C4 B9 F6 E2 E1 F3 C6 B3 B3 G8 B3"),
    ("2026-09", "E5 D5 E4 E6 D4 C4 F7 C6 C5 D6 B6 A7 E3 F2 E2 E1 G3 F3 F4 F6 G6 F5 G4 H4 G5 G7 G2",
     "E5 D4 D4 E6 C4 C4 F7 C3 F6 B3 F6 E3 F6 F2 F6 E1 F6 G7 F6 F6 G6 G5 G4 H4 G5 G7 G2"),
    ("2026-09", "E6 E5 F5 F6 G4 H3 G7 G6 H6 G5 H4 H5 I4 F4 G3 D6 C7 E7 D8 C5 F8 D5 E9 D7 I5",
     "E5 E4 D5 G4 D4 D7 D4 G3 D4 D7 D7 D4 F7 F4 D6 D7 C4 D7 C5 D4 F8 E8 C8 I5 I5"),
    ("2026-09", "E5 D4 E6 E4 F4 D6 D5 F5 G6 F6 F7 C4 H5 E8 G3 H2 G4 F3 G5 H6 G2",
     "E5 D4 E4 E4 F4 D6 D5 C5 F7 C4 C4 C4 E8 E8 G8 C5 G8 G5 G5 G7 G2"),
    ("2026-09", "E5 F4 D6 C7 D5 D4 F5 G5 E4 E3 D2 C5 B6 C6 C4 E6 H6 C8 C9 D7 B9 B8 D8 E7 F7 F6 H4 C2 G6 H5 H7 I8 D3",
     "E5 D4 E4 D4 D5 F5 E6 C5 C5 E3 C5 C5 F2 C6 C4 F7 D3 D3 C9 D3 D3 F2 D3 F7 F7 B5 D3 G6 H7 H7 H7 I8 D3"),
    ("2026-09", "E5 D5 D6 C7 C6 B6 D7 D8 E9 E8 A5 E6 E7 B5 C5 B4 B7 F8 C8 C4 B3 G8 G3 F7",
     "E5 D4 D4 F4 E6 E6 E6 E6 E6 E6 E6 E6 F7 G8 B4 B4 F8 B3 G8 B3 B3 G8 H8 F7"),
    ("2026-09", "E5 F7 F5 E4 G5 D5 H5 E6 I5",
     "E5 D4 F4 G5 E6 D5 F4 I5 I5"),
    ("2026-09", "C5 D5 B5 C6 B6 B7 C7 A8 D6 E4",
     "E5 D5 D4 D4 B7 B7 E4 E4 E4 E4"),
    ("2026-09", "E5 F5 E4 E6 E3 E2 D4 F2 C4 F4 F3 D5 B4 A4 D3 C3 C5 B6 G3 H3 C6 G4 C7 D7",
     "E5 D4 F4 E6 G4 F6 G4 D7 F6 F4 F6 D7 C3 A4 C3 C3 F6 G2 H3 H3 G4 G4 I2 I2"),
    ("2026-09", "D4 C4 D3 D5 E4 C2 C3 E3 F5 B3 E6 G4 G6 H7 A2 F6 E5 E7 F7 G5 F4 H4 G3 I3",
     "E5 E5 E5 D5 E6 E6 E6 E6 E5 E5 E6 F6 G6 H7 F6 F6 D7 E7 G5 H5 D8 H4 I3 I3"),
    ("2026-09", "E5 E4 E3 D4 F4 D6 G5 H6 G3 H2 D2 C1 F2 F5 G6 C5 G4 G7 G2",
     "E5 D4 D4 D5 F4 D5 G5 D2 D5 D5 D2 C1 G4 D5 D3 G4 G4 G7 G2"),
    ("2026-09", "E5 E6 F5 D5 G5 F4 H5 I5 H6 H4 H7 G6 H8 H9 F6 G7 G8 C4 F7 F8 E8 B3 A2 D4 D6 D3 D2 E3 F3 F2 G4 G3 E7 E1",
     "E5 D4 D6 D5 F7 D6 F7 I5 C4 F7 D4 E4 H8 H9 F6 D4 D4 E4 F7 F9 D4 D4 A2 D4 E4 E4 E4 E4 E4 E4 E4 C5 E1 E1"),
    ("2026-09", "E5 F5 E4 F4 E6 E3 F3 D4 D5 G2 E7 E8 C5 D6 F7 G8 C7 D7 B5 A4 C6 A5 B7",
     "E5 D4 F4 E6 F6 E3 F6 F6 E7 C6 C5 E8 C6 G5 C6 C4 C6 D7 C6 A5 A5 B7 B7"),
    ("2026-09", "E6 E5 F6 D6 C7 D7 D8 E7 F7 F8 G9 C5 B4 D5 F5 F4 G6 H6 G4 E3 D4 G5 I7 D2",
     "E5 E4 D5 D6 F4 D5 D5 D5 C5 C5 C5 C5 B4 D5 F5 F3 D3 E4 A5 E3 H3 G5 I7 D2"),
    ("2026-09", "E5 E6 E7 F6 D6 G6 C7 H6 I6 F7 F4 G3 B8",
     "E5 D4 D6 D5 D6 F5 F4 F4 I6 F4 F4 G3 B8"),
    ("2026-09", "E5 D6 F6 G7 E4 E3 F4 G4 G6 D3 F3 F5 D5 C6 G2 H1 H6 I6 H3 C5 B4 B6 D4 C4 A6 C7 C3 C8",
     "E5 D4 D5 D4 F5 E7 F5 D4 D4 F5 F3 F5 D5 C6 E6 H1 E6 E6 E6 E6 H5 D4 D4 C4 C3 C3 C8 C8"),
    ("2026-09", "E5 D6 F5 G5 F6 F7 D4 C3 E4 E6 D3 C2 C4 F4 E2 F1 E3 E1 B5 A6 C5 D5 B6 A7 F2",
     "E5 D4 D5 D5 F6 D4 E4 G7 E4 G6 D5 G6 C4 F4 B4 B5 C5 E1 C5 A6 C5 D5 F2 F2 F2"),
    ("2026-09", "E5 E4 F5 D3 G5 C2 H5 I5 D5",
     "E5 D4 D4 D5 F4 D5 D5 I5 D5"),
    ("2026-09", "E5 E6 F6 G7 E7 D8 D6 G4 C5 F8 G5 H4 D5 F5 B5 A5 H3 F4 E4 E3 B4 B6 A3",
     "E5 D4 D6 F5 F5 G5 F5 F8 C5 F8 F4 F5 F5 F5 D7 A5 D7 C8 D4 C8 B4 A3 A3"),
    ("2026-09", "E5 D5 D4 C3 C4 E4 F3 D3 F5 G5 F4 F2 F6 F7 G7 H8 D6 G3 E6 G6 G4 D7 E7 H3 F8 G9 C6 B6 C5 C7 B4",
     "E5 D4 D4 F6 E4 E4 F3 F5 F5 F4 F6 F6 D6 F7 G3 H8 E6 C7 C7 C6 C6 D7 E8 C6 C7 C5 C7 B6 C7 B4 B4"),
    ("2026-09", "E5 F4 E4 E3 G5 F5 F3 G2 F6 D4 F2 H4 G6 H6 G7 G4 H8 I9 G8 G9 F8 E8 H9 H3 E6 H5 H7 H2",
     "E5 D4 E4 E3 G5 F5 F6 D5 F6 E7 E7 E7 E6 E6 E6 G4 E6 I9 G8 G9 E6 E8 E6 H3 H2 H5 H7 H2"),
    ("2026-09", "E5 D4 F4 D6 D5 F5 E4 G4 G3 H2 F3 G2 F2 C6 E3 D3 E2 I1 E1",
     "E5 D4 E4 D6 D5 C5 E6 E3 C6 E6 F3 C6 E3 E6 E3 E2 E2 E6 E1"),
    ("2026-09", "E5 C5 D5 F5 F4 F3 D6 G3 C4 E6 G4 E4 C7 A8 B8",
     "E5 D4 E4 C4 D4 D6 D6 C7 E3 E3 D4 D4 D7 B8 B8"),
    ("2026-09", "E5 F6 D6 F4 C7 E4 F7 E7 G5 F3 F5 D5 C6 G4 H5 I5 H4 C8 B8 A9 E8 D9 B5 D7 B6 A6 B7 B9 B4",
     "E5 D4 E4 F4 F5 G5 F5 F5 D5 F5 D4 D5 C6 G4 D4 I5 H4 C3 C4 A9 H3 H1 C4 F9 C4 B4 B7 B9 B4"),
    ("2026-09", "E5 D5 D4 F6 E4 C4 E6 E7 F4 D8 G5 F8 E3 H6 E2",
     "E5 D4 D4 F6 F4 E6 E6 E7 E3 G5 G5 E3 E3 E2 E2"),
    ("2026-09", "E5 F6 F4 D6 G5 H6 F3 F2 G3 F1 E3 H3 H2 I1 D3 C3 E4 E6 G6 F5 G4 G2 G7",
     "E5 D4 E4 D6 E6 D5 E6 D5 E6 H3 G4 D3 G6 I1 D3 C3 G6 E6 G6 B6 G4 G7 G7"),
    ("2026-10", "E5 F5 D4 F6 F4 D6 E3 E6 G6 D7 G4 C8 B9 C6 B6 C4 G5 C5 C7 G7 D2 H6 C1",
     "E5 D4 F4 E6 F4 E4 E4 E6 C6 G4 G4 B6 B9 C4 B6 E4 C5 C5 C7 C3 D2 H6 C1"),
    ("2026-10", "E5 E4 E3 D4 F4 G5 G3 F3 H2 F7 D6",
     "E5 D4 D4 D5 F4 D5 G3 D6 H2 I1 I1"),
    ("2026-10", "E5 G3 D5 C5 F5 G5 G4 H3 E6 D7 E4 E3 F3 F4 D2 G2 H6 G6 G7 C6 C7 F6 E7 E8 F9 B5 A4 D4 F2 B6 A7 D6 A6 F7 H5 E2 A5 A3 A8",
     "E5 D4 D5 C5 D4 E3 E4 E6 D4 E3 E4 E3 F3 C6 G2 C6 D3 G6 C6 D4 D4 D4 C4 E8 B5 B5 A4 D4 F2 A7 A7 B8 F7 A5 A5 A5 A5 A8 A8"),
    ("2026-10", "E5 F4 F5 G5 D5 C5 E3 E4 D4 F2 E6 C4 C3 F6 F3 D3 E2 E7 D8 H4 I3 G4 I4 G3 E1 G6 G2 G7",
     "E5 D4 E4 G5 E3 G4 D4 E4 D4 D6 C3 G4 D7 F6 D3 D3 D7 G4 H4 H4 I3 G4 I4 D6 G6 G2 G7 G7"),
    ("2026-10", "E4 D3 D5 C5 C6 F3 D7 D6 B7 A8 E8 B5 E6 E7 B4 E3 C3 A5 C4 F8 G9 G3 H3 F4 F7 D4 G8",
     "E5 E6 D4 F3 C4 F3 E6 D6 B7 A8 E7 B5 E7 E7 F8 C4 G3 C4 C4 G3 G9 G3 H3 B3 B3 G8 B3"),
    ("2026-10", "E5 D6 D5 C5 B4 E7 C6 F8 G9 F6 F7 F4 E6 G5 H4 D8 C9 E3 H6 D2 C1 D4 F2 B6 A7 E8 G8 B8 C8 E9 H9",
     "E5 D4 D5 C5 E4 C4 E4 E4 G9 E4 E4 G5 E6 C4 C4 C4 C9 G8 C4 G8 C1 G8 C4 G8 A7 G8 C4 H9 C4 C4 C4"),
    ("2026-10", "E3 F4 D4 G3 G2 H4 F2 G1 E2 I9 D2 H2 C2",
     "E5 E5 F3 E5 E5 F5 E5 C5 E5 H2 D2 H2 C2"),
    ("2026-10", "E5 E4 F6 C5 C3 D4 E3 F3 D1 D5 G2 B5 C6 C4 F4 D3 E2 D2 A6 D6",
     "E5 D4 D4 D4 F4 D4 F4 B4 F4 D5 C6 C4 D7 D6 F4 D3 F1 D6 D6 D6"),
    ("2026-10", "E5 E4 F5 G5 F4 F3 F6 D4 F7 F8 E6 D7 D6 G3 G6 H2 G7 G2 H6",
     "E5 D4 D4 D5 F4 F6 D5 G3 D5 F8 D5 D5 D6 G3 C6 H6 C6 H6 C6"),
    ("2026-10", "D3 E5 D4 D5 C4 E4 E2 F5 B5 F1 A6",
     "E5 D5 E3 D5 C5 E4 E3 B5 B5 F1 A6"),
    ("2026-10", "D4 E5 C5 C4 E3 F4 D3 B6 D5 F2 D6 D2 D7",
     "E5 E5 E4 E3 D6 F2 F2 F2 F2 D6 D2 D7 D7"),
    ("2026-10", "D3 F3 E3 E4 G2 E2 G4 F4 F2 D4 G5 G3 C3 E5 C4 H2 D6 I1",
     "E5 D5 D5 F4 D5 D5 D4 F4 F5 D4 G5 G6 E5 B4 D6 H2 I1 I1"),
    ("2026-10", "E5 F4 F5 G5 E3 H6 I7 H7 E4 E2 E6 E7 D7 G4 C8 B8 B9",
     "E5 D4 E4 G5 E3 E4 C5 E4 C5 E6 D3 E7 D3 G4 D5 B9 B9"),
    ("2026-10", "C5 D4 D5 E5 E4 F2 B4 A3 C3 A5 A4 C4 D1 D2 H8 E2 C2 G2 H2 B3 G8 D3 D6 E7 F7 B5 A6 F1",
     "E5 D5 E5 E5 C3 C3 F3 F6 F3 C6 C6 C6 C6 F3 F3 F3 G2 G2 H2 F5 C6 F5 B5 B5 B5 B5 F1 F1"),
    ("2026-10", "E5 E4 D5 C4 D6 D4 F4 G3 G5 F5 C7 B8 H6 E3 E7 C5 B6 D7 D8 A5 F6 B4 C9",
     "E5 D4 D4 F5 D4 F5 F4 C7 C5 F5 G6 B8 G6 E3 D3 D3 B6 D3 F6 F6 F6 H4 H4"),
    ("2026-10", "E5 D4 D5 C5 E3 E4 F4 G3 G5 H5 H6 D2 I7",
     "E5 D4 E4 C5 E3 E4 F4 D6 G5 H6 D2 I7 I7"),
    ("2026-10", "E5 D4 D5 C5 E4 E3 F2 B6 A7 D6 C6 F4 F3 B7 G2",
     "E5 D4 E4 C5 E3 E3 F2 C6 A7 C6 F5 F3 F3 G2 G2"),
    ("2026-10", "E5 F5 F6 G7 E4 E6 D4 C3 D5 D7 D6 D3 F3 C6 F4 G4 C4 B4 C5 B5 E8 E7 F7 F8 G2 H1 E3 H3",
     "E5 D4 F4 D4 E6 E6 G4 C4 D7 G4 G4 G4 G4 G4 G4 G4 H3 H3 C8 H3 C8 H3 C8 H3 C8 H3 H3 H3"),
    ("2026-10", "E5 D6 F4 D5 E6 E4 E7 E8 D7 C7 D8 D4 D3 C5 B6 C6 B7 F3 G2 C4 B4 C8",
     "E5 D4 D5 C5 D4 E4 D4 D7 D7 F5 F5 F5 F5 F3 F5 C6 F3 C4 G2 C4 C8 C3"),
    ("2026-10", "E5 F3 F4 G3 E3 G5 E4 E2 E6 E7 F5 D5 D3 D4 G6 H7 C2",
     "E5 D4 F6 D6 E3 G5 E4 E6 G4 E7 G4 G4 G4 G6 C2 H7 C2"),
    ("2026-10", "E5 F6 F5 D5 G5 H5 G4 E6 F4 E4 G3 G6 H3 H4 D6 C7 H2",
     "E5 D4 E4 G5 E6 D6 E6 E6 G6 C4 G3 G2 H2 D6 H2 H2 H2"),
    ("2026-10", "E5 F4 F5 G5 D5 C5 E4 E3 D4 D2 H6 C1",
     "E5 D4 E4 G5 E3 G4 D4 E3 H6 D2 H6 C1"),
    ("2026-10", "E5 E6 E7 D6 C6 F6 G6 D7 C8 F5 G4 F4 F3 F7 F8 G5 H5 I6 H6 E3 E2 D2 D3 C1",
     "E5 D4 D6 D5 F6 D5 D5 D5 D5 F5 C5 D5 F7 F7 F8 D5 D5 E2 C5 D5 C5 D1 D1 C1"),
    ("2026-10", "E5 F4 G5 F5 F3 F6 F7 E4 G4 G6 E6 H6 E7 H7 G7 I8",
     "E5 D4 E4 F6 F6 E4 E4 E4 D3 G6 D3 D3 D3 D3 I8 D3"),
    ("2026-10", "E5 E4 E6 F4 G4 D4 C4 F5 G6 F6 F7 D3 C2 E3 F3 C3 B3 D2 D1 G5 H6 C1",
     "E5 D4 D4 D5 D4 F5 F5 D5 D5 F6 F7 D5 D5 D5 D5 D5 D5 D5 D5 D5 D5 C1"),
    ("2026-10", "E5 F5 F6 D4 E4 F4 E6 E7 F3 E3 D3 G5 F2 D2 H6 C1",
     "E5 D4 F4 D4 D6 E6 E3 E3 D5 D5 C6 C5 H6 D2 H6 C1"),
    ("2026-10", "E5 E6 F5 F6 G6 D7 C8 D6 C6 D5 D8 C4 B3 F7 G8 B5 C5 C7 B7 E7 G7 D3 D4 E2 G5 F1",
     "E5 D4 D6 D5 D6 D5 E4 D5 E4 D5 D4 C4 F7 E7 G8 G7 D3 D3 E8 D3 G7 D3 D4 E2 F1 F1"),
    ("2026-10", "E5 F4 D4 F6 F5 G5 E3 E4 C5 F2 B6 A7 D5 B5 D3 D2 D6 D7 C3 F3 B3 A3 C4 C6 E6 F7 A2",
     "E5 D4 E4 F6 F5 G5 E3 E7 C5 B6 D5 A7 D5 B5 D3 D6 F3 D7 E7 B3 B3 A3 C4 A2 E6 F7 A2"),
    ("2026-10", "E5 D4 D5 C5 E3 E4 F4 D6 F3 B4 C4 E7 F8 A3",
     "E5 D4 E4 C5 E3 E4 F4 D6 G5 F5 E7 E7 F8 A3"),
    ("2026-10", "E5 E6 F6 F7 G7 H8 D4 C3 D5 C5 D6 D7 D3 D2 F4 C7 G3 H2 E4 G4 C4 B4 E1 E7 B7 F5 E3 H3",
     "E5 D4 D6 F5 D5 D4 D5 C3 D5 F5 D3 D7 F5 D2 F5 G3 E4 H2 E4 C4 F5 B4 F5 F5 B7 F5 H3 H3"),
    ("2026-10", "E5 D6 E6 E7 C5 D5 D4 D7 E4 D8 D9 F6 C9 G5 H4 E3 F4 G4 C4 B4 C6 C7 F7 B7 A7 B6 B5 E9 E8 A5",
     "E5 D4 D5 E7 C5 D5 D4 F6 E3 E3 D9 E3 E3 E3 H4 E3 E9 G4 C4 B4 E9 C7 F7 G3 A7 B6 C3 G6 A5 A5"),
    ("2026-10", "E5 F5 F6 G5 G7 H8 D4 C3 D6 F4 E7 F8 D7 F7 D5 D8 D3",
     "E5 D4 F4 D4 E6 D4 D6 C3 D6 E6 D5 E3 E6 D3 D5 D8 D3"),
    ("2026-10", "E5 F6 F5 G5 G6 E7 H4 D8 C9 E4 E3 F8 F9 D6 G9 C5 B4 E8 G8 C8 B8 D5 B5 D7 D4 D9",
     "E5 D4 E4 G5 E7 E4 H4 E4 C9 E4 D5 D5 C5 D5 C5 D5 B4 D7 C8 D5 B8 D5 D9 D7 D9 D9"),
    ("2026-10", "E5 D6 D5 C5 E6 C4 C6 E7 F8 B4 A3 E4 B7 D4 F4 E3 A4 F2 G1 B6",
     "E5 D4 D5 C5 E4 E7 E4 E4 B4 B4 A3 E4 D4 D4 F4 A4 A4 F2 G1 B6"),
    ("2026-10", "E5 D4 D6 F4 E4 E3 C5 D5 E7 B4 F8 G9 E6 E8 F6 C6 G6 H6 G5 H4 D8 C9 F5 F9 H7 I8 D3",
     "E5 D4 E4 F4 E4 E3 C5 G5 E7 F8 E6 G9 E6 E8 C6 G6 G5 H6 G5 D8 G7 C9 G7 D3 D3 I8 D3"),
    ("2026-10", "E4 D5 E6 E5 F5 D7 D4 F4 D3 G6 D6 F7 G7 E8 D9 C6 F9 B5 A4 H5 G5 I4",
     "E5 E6 D4 E5 F5 D3 G6 F4 D6 G6 D6 C5 E3 B5 H5 C5 B5 B5 A4 C5 I4 I4"),
    ("2026-10", "E4 D5 D4 C4 E6 E5 C5 B6 F6 B5 B4 D6 D7 C7 A5 B8 F4 A9",
     "E5 E6 D4 C4 E6 E5 F5 F4 F5 G6 F5 D3 F4 F5 F4 F4 F4 A9"),
    ("2026-10", "E5 E4 F4 G3 D6 C7 D7 D5 C6 E6 D8 F3 G2 E3 H3 D3 C3 C4 D4 B3 F7 A2",
     "E5 D4 D4 D6 F5 G6 F6 D5 F3 E6 F7 C4 E8 F7 D3 C4 C3 F5 F7 B3 F7 A2"),
    ("2026-10", "E5 E4 F5 D5 G5 H5 G6 C6 F3 B7 A8 D6 F4 F6 E6 B6 D7 C8 G4 H3 G7 C7 G8",
     "E5 D4 D4 D5 F3 D4 F3 F3 F3 F6 A8 F6 F6 F6 E3 G4 G4 G4 G4 H3 G3 G8 G3"),
    ("2026-10", "E4 E5 F5 D5 G6 E6 H7 D3 I8",
     "E5 E6 D5 D3 E6 D3 D3 I8 I8"),
    ("2026-10", "E4 E5 F5 G6 G4 F6 E6 H3 D5 D4 G7 F3 D7 C8 F7 C7 E7 H7 G8 C4 H9",
     "E5 E6 D5 D3 F4 F4 D4 D7 D7 F4 C3 F7 F7 C8 F7 B2 C4 H7 C4 H9 H9"),
    ("2026-10", "E5 D6 E7 E6 D5 F6 C6 F5 D7 F7 F8 G6 H6 F4 F3 E4 H7 I4 H4 H5 H8 E8",
     "E5 D4 D5 E4 F6 F5 C6 F5 D7 G6 F4 E4 H6 E4 F3 E4 D3 G4 H5 H5 E8 E8"),
    ("2026-10", "E6 D6 D7 E7 F5 C8 F8 E8 C5 E5 G4 H3 F6 F7 F4 H5 F3 F2 G6 G3 H6 I6 E4 H4 D3 H7 C2",
     "E5 E4 E5 F5 C5 G4 F8 F6 F7 E5 F4 H3 F4 F4 F4 E4 G6 F2 G6 H6 E4 I6 E4 D3 D3 H7 C2"),
    ("2026-10", "E5 E3 D4 D3 F4 G3 F3 F2 E4 G4 D5 G2 F5 G5 G6 G1",
     "E5 D4 D5 C3 F4 G3 F3 F6 E4 C4 D5 G2 G5 G5 G6 G1"),
    ("2026-10", "E4 D3 D4 E3 C4 F4 D2 C3 B3 C2 B2 D5 B4 B1 A4",
     "E5 E6 D4 C4 C4 F4 C3 C3 F3 F3 D5 B5 B4 A4 A4"),
    ("2026-10", "E5 E4 D4 D3 F6 C3 G7 H8 F5 D5 F3 F4 G5 H4 H5 I5 G4 E2 G6 G8 G3",
     "E5 D4 D4 F6 F5 C3 F5 H8 F5 F3 F7 F4 G5 C6 G4 I5 G4 D1 G6 G8 G3"),
    ("2026-10", "E5 D4 D6 E3 C7 F4 B8 A9 C5 G5 D2 E4 C4 C3 C6 C8 E6 F6 B6 A6 E7 D3 B4 F8 A3",
     "E5 D4 E4 F4 C5 F4 C5 A9 C5 E4 H6 C4 C4 C6 E7 C8 E6 B6 E7 A6 E7 G4 B4 F8 A3"),
    ("2026-10", "E5 D6 F6 D4 G5 D5 D7 D3 D2 E7 C5 F5 E3 E4 F4 C1 H6",
     "E5 D4 D5 D4 D5 D5 D3 E4 D2 E4 F5 F4 E3 F4 F4 H6 H6"),
    ("2026-10", "E5 F5 F6 G7 G5 E7 F4 H6 D6 C7 D7 G3 D4 C3 D5 D3 D8",
     "E5 D4 F4 D4 E6 E7 F4 D7 E4 C7 D7 D4 E3 D5 D5 D8 D8"),
    ("2026-10", "E5 F5 F6 G7 G5 D4 E7 H4 D8 C9 E6 H6 E4 E8 E3",
     "E5 D4 F4 D4 E6 E7 D6 D8 D8 C9 D6 E4 E4 E8 E3"),
    ("2026-10", "E5 D5 D6 C7 D4 F6 C5 B4 E3 F2 B6 A7 E6 C6 E4 E2 E7",
     "E5 D4 D4 F4 E6 F6 E4 E7 E7 F2 B6 A7 F4 E4 E4 E7 E7"),
    ("2026-10", "E5 E4 F4 D6 D4 F6 E3 D2 D3 F3 C5 F2 B6 A7 D5 F5 B5 A5 C4 C3 E2 A6 F1",
     "E5 D4 D4 D6 F6 F6 E3 C6 G5 C6 C6 F2 D5 A7 D5 B5 C3 A5 B3 E2 E2 F1 F1"),
    ("2026-10", "E5 D6 F4 F6 E6 E7 G5 D8 C9 D7 D5 F5 C4 F7 C7 G7 H7 C5 B4 F8 G9 F9",
     "E5 D4 D5 C5 E6 E7 G5 C5 E3 D5 D5 C5 E4 F7 B3 F8 H7 F8 F8 F8 G9 F9"),
    ("2026-10", "E5 D6 E7 E6 F6 C6 G5 B6 A6 H4 G7 H8 G6 H6 G4 G8 G3",
     "E5 D4 D5 E4 F6 D5 D4 H4 A6 D8 D4 D4 F5 G4 G4 G8 G3"),
    ("2026-10", "E5 D5 D6 C7 F4 G3 E3 G5 E4 E6 E2 E1 G4 F2 H4 I4 D4",
     "E5 D4 D4 F4 E6 C6 F6 E4 F6 E6 G4 E1 G4 H4 D4 I4 D4"),
    ("2026-10", "E5 F6 G6 G5 H4 F4 H6 F5 H5 F7 F8 F3",
     "E5 D4 E4 G5 E7 F4 E3 F5 F7 F3 F8 F3"),
    ("2026-10", "E5 E4 D4 F6 F4 F5 D6 G3 C7 B8 D5 G4 D7 D3 D8",
     "E5 D4 D4 F6 D6 D6 D6 C7 C7 B8 E3 D3 D3 D8 D8"),
    ("2026-10", "E5 E3 D6 F4 F5 D5 E6 G5 H6 E4 F6 G6 C6 B6 D4 G7 G4 H3 C7 G3 C8 F3 D7",
     "E5 D4 D5 F4 G5 G5 G5 C6 H6 E4 G4 G6 C6 B6 G4 C3 G4 H3 E8 C8 C8 D7 D7"),
    ("2026-10", "E4 D5 B3 E6 C4 D4 D3 F5 D7 E5 C5 G5 H5 F6 C3 G7 H8 C6 D6 G4 G6 F7 F4 F8 E3 F9",
     "E5 E6 D4 D4 D4 D4 D3 F5 E3 E5 C5 C3 H5 C3 C3 H8 H8 C2 E3 F3 E3 F3 E3 F8 F9 F9"),
    ("2026-10", "E5 F5 D6 F4 F6 D4 E6 C6 G6 H6 E4 E3 E7 E8 G5 D7 D8 H4 C9",
     "E5 D4 F4 C7 F6 E6 E6 G6 G6 H6 E8 E3 G5 E8 G5 H4 H4 H4 C9"),
    ("2026-10", "E4 D5 C4 D4 D3 F5 B5 A6 E5 E2 E3 F3 E6 E7 D1 F2 D2 F4 F6 F1",
     "E5 E6 D4 D4 D3 F5 E5 E2 E5 E3 D6 F3 F4 E7 F4 F6 F6 F4 F6 F1"),
    ("2026-10", "E5 F4 D5 G5 C5 F5 B5 A5 F6 G7 D4 D6 C3 B2 E3 F2 B6 A7 C4 C6 C2 C1 B4 E4 B7 B8 B3",
     "E5 D4 E4 F5 E4 F5 E3 A5 E3 D4 E3 G6 C3 B2 E3 F2 F3 A7 F3 C6 F3 C1 F3 F1 B7 B8 B3"),
    ("2026-10", "E5 D6 F6 D4 G5 E7 F4 H6 F5 H5 F7 F8 F3",
     "E5 D4 D5 D4 D5 D5 F5 D5 F5 F3 F3 F8 F3"),
    ("2026-10", "E5 F5 F6 G7 G5 H4 E7 D8 E6 D6 E4 E8 E3",
     "E5 D4 F4 D4 E6 E7 E6 E4 D6 E4 E4 E8 E3"),
    ("2026-10", "E5 D5 E4 E6 C4 D4 D6 F5 F4 G3 C7 B8 D7 D8 C8 B9 B7 A7 E7 F7 C6 F6 C5",
     "E5 D4 D4 E6 C4 D4 D6 F4 C7 C7 G4 B8 C5 H3 E7 E7 C5 E7 C5 F7 C5 C5 C5"),
    ("2026-10", "E5 F5 E6 F4 D5 E4 F6 G6 H7 D3 C2 G4 H4 G5 D4 H2 D6 D7 H8 G3 G7",
     "E5 D4 F4 E4 E4 E4 D4 G6 D3 D3 C2 H4 D4 G7 G7 G3 C3 G3 C3 G7 G7"),
    ("2026-10", "E5 F4 F6 G6 D4 C3 D6 D3 E3 E4 C5 F5 B6 H7",
     "E5 D4 E4 D4 G5 G7 D5 D3 E3 C5 F5 F5 H7 C2"),
    ("2026-10", "E4 D5 F5 D3 D4 C4 C3 B2 E5 B5 E2 E6 E3 E1 C5 B3 B4 A2",
     "E5 E6 D4 D3 D4 F4 E6 E5 E6 E2 E2 E6 B3 E1 B3 B3 F7 A2"),
    ("2026-10", "E5 E4 D6 F4 D4 D5 F6 C3 G7 H8 C6 E6 F7 C4 E7 D7 H7 I7 F8 F5 C5 G8 G9",
     "E5 D4 D4 F4 D4 D5 F6 G7 G7 H8 F3 E6 F7 E7 E7 D7 C5 I7 C5 B3 C5 G9 B4"),
    ("2026-10", "D3 E4 F3 E3 E2 F4 D2 D4 C4 F1 B5 A6 G2 F2 G1 C5 B6 G4 H4 B4 H3 E5 E6 D6 A3 C7 B8 G3",
     "E5 D5 E3 E3 E2 E5 D4 E5 C4 B5 G4 A6 G4 G4 C5 E5 B6 E5 H4 E5 E7 E5 E7 D6 A3 G3 G3 G3"),
    ("2026-10", "E5 F4 E3 E4 D4 F6 F5 G5 C5 D5 F2 B6 G1",
     "E5 D4 E4 F5 D4 F5 C5 D5 C5 B6 F2 G1 G1"),
    ("2026-10", "E5 E6 D5 F5 D7 D6 B7 C6 F6 C7 D4 B6 A6 C5 C3 G6 G7",
     "E5 D4 D6 F5 D7 D6 F6 C6 F6 C3 C5 C3 A6 C3 C3 G7 B2"),
    ("2026-10", "E5 E4 D4 C3 C5 E3 B3 D3 B4 D6 B1 B2 B5 B6 D5 F5 A5",
     "E5 D4 D4 F6 D5 D5 D5 D5 D6 D5 B5 F3 F5 D5 D5 F5 A5"),
    ("2026-10", "E5 D4 F6 C5 F4 D6 D5 B5 F5 F7 G5 H5 E7 F2 H4 D8 I3",
     "E5 D4 E4 F4 E3 D6 E3 F5 F5 F3 E3 H5 F3 H4 H4 I3 I3"),
    ("2026-10", "E5 E4 D4 D5 F6 C3 C6 E3 D6 E6 F4 G3 C7 B8 G7 H8 F7 F5 E7 D7 C8 G4 H3 G5 C5 C4 C9",
     "E5 D4 D4 F6 F6 C3 F3 E6 D6 E6 C7 G3 C7 B8 C5 H8 C5 F5 D7 D7 H7 D3 H3 D3 C5 C9 C9"),
    ("2026-10", "E4 D5 C4 D4 D3 B5 F5 G6 C2 B1 C3 C5 A5 B6 B4 E3 D2 A7",
     "E5 E6 D4 D4 D3 F5 E5 G6 C2 B1 C3 C6 E3 E3 E3 E3 F2 F2"),
    ("2026-10", "E5 D4 E4 E2 E6 E3 E7 E8 C5 D5 D6 F8 C7 B8 D7 B7 C8 B9 C6 C9 C4",
     "E5 D4 E4 E3 D5 E7 F5 E8 C5 D6 D6 F8 C7 B8 D7 C8 C8 C4 C6 C9 C4"),
    ("2026-10", "E5 F6 G7 E7 F5 G5 G6 H7 H4 H6 F7 E8 E6 G8 I6 D7 I4 D8 C9 F8 H8 C8",
     "E5 D4 E4 F5 G5 G5 H4 H4 H4 C5 F4 E3 E4 D8 C8 D8 D8 D8 C9 F8 H8 C8"),
    ("2026-10", "E5 E4 D4 D3 F5 D5 F6 C3 F3 F4 G7 H8 G5 H4 H5 I5 G4 E2 G6 G8 G3",
     "E5 D4 D4 F6 F5 D5 F6 G7 F7 F4 E6 H8 G5 G4 G4 I5 G4 D1 G6 G8 G3"),
    ("2026-10", "E5 D3 F6 D4 D5 F5 E6 E4 C4 B3 F7 G8 D6 G6 C6 C2",
     "E5 D4 D5 D4 E6 C5 E4 E4 G6 C2 G6 G8 G6 C2 H7 C2"),
    ("2026-10", "E5 F3 F6 E4 D4 C3 G7 H8 D5 C5 D6 D3 D7 D8 G3 E3 B3 C4 F4 C7 H2",
     "E5 D4 F6 D4 D5 C3 D5 H8 D5 D3 D3 D3 G3 D8 G3 F4 B3 C7 F4 H2 H2"),
    ("2026-10", "E5 E3 D6 F4 G5 D2 D5 F5 D4 D3 D7 D8 F6 C3 G7 H8 G6 E6 G4 G3 F3 E2 G8",
     "E5 D4 D5 F4 G5 D5 F6 F5 F6 D7 D8 D8 F6 G7 F3 H8 F3 B3 G4 G8 G8 G8 G8"),
    ("2026-10", "D5 E4 D3 E5 E3 F4 D4 D6 G3 C7 B8 F3 G2 G4 H4 F2 F1 F5 F6 H3 I2 E6 D7 E2 D1 H5 D2",
     "E5 E4 F5 D4 E6 D6 G3 D6 C7 F3 B8 F3 E6 E6 F2 C5 F5 E6 F6 E6 E6 E7 D7 E7 D1 D2 D2"),
    ("2026-11", "E5 F4 E4 E6 E3 F6 D6 F5 F3 F7 F8 D5 G8 C4 B3 E8 G6 G9 D9 D7 E7 G4 D3 H3",
     ""),
    ("2026-11", "E5 F4 F6 D4 E4 E3 G5 G1 F5 F2 G4 C5",
     ""),
    ("2026-11", "E5 D4 D6 F4 E4 E3 G5 F2 C5 F5 F3 D5 E7 F8 B4 A3 F6 E6 D8 C9 H4",
     ""),
    ("2026-11", "E3 D4 E4 E5 C3 D5 D3 F3 F5 D2 C2 G6 B1",
     ""),
    ("2026-11", "E5 D4 D6 E3 C7 F4 E7 F7 C5 B4 B8 A9 E6 E4 C4 D5 C6 C8 C3",
     ""),
    ("2026-11", "E5 E4 D4 C3 C5 E3 D5 F5 B5 A5 D3 D2 C4 B4 D6 E1",
     ""),
    ("2026-11", "E5 D4 E3 E4 F4 D6 C5 D5 D3 D7 D8 C6 F3 B7 A8 G3 C3 B3 C7 E6 F6 C4 F7 A2",
     ""),
    ("2026-11", "E5 D3 D6 F4 E6 E4 F6 G6 D4 C3 C6 B6 G7 H8 F5 D5 D7 E8 C8 G4 B9",
     ""),
    ("2026-11", "E5 E4 D4 C3 C5 D5 E3 F2 B6 A7 D6 C6 B7 C4 B4 A3 B5 B3 B8",
     ""),
    ("2026-11", "E5 F6 F5 G5 F4 D6 E7 E6 G6 H7 F7 H5 H4 G4 D7 C7 F3 F2 C6 B5 E3 E2 D3 C3 E4 C2 D5 G2 B7",
     ""),
    ("2026-11", "E5 F4 E6 E7 E4 E3 D6 F6 F5 G5 D8 H6 I7 D2",
     ""),
    ("2026-11", "E5 F4 E4 E3 E6 E7 F7 G5 H6 F6 H4 D8 C9 D2 C1 F5 F3 H5 D5 C6 C4 G8 B3",
     ""),
    ("2026-11", "E5 F4 E4 E3 E6 E7 G5 D2 C1 H5 F5 D5 G4 H3 G6 G3 F3 H4 H7 H2 I8",
     ""),
    ("2026-11", "E5 E4 D5 F5 D3 D4 F4 C4 B4 G6 H7 G7 D6 G3 C7 B8 C5 B5 E7 F8 A3",
     ""),
    ("2026-11", "E4 D5 C4 D4 D3 F5 E2 B5 C5 E5 E3 C3 B2 F6 G7 F4 F3 F7 F8 G4 H3 G3 H2 G5 H5 G2 G6 G1",
     ""),
    ("2026-11", "E5 F4 D6 E3 G5 G3 D3 E4 D4 D5 F6 G7 C3 B2 E7 H4 D8 C9 C5 F8 C6 E6 C4 G4 C7",
     ""),
    ("2026-11", "E5 F5 F6 D4 G7 H8 E6 E4 D6 G6 H7 D3 C2 C6 C4 C5 F7 E7 D5 G8 B3",
     ""),
    ("2026-11", "E5 F5 F6 G7 D4 C3 E6 G6 G5 E7 F7 D5 G8 C6 E4 C4 C5 F8 E3 E2 F2 B5 G1",
     ""),
    ("2026-11", "E5 D6 C5 D5 D4 F6 E6 E4 F3 F5 F4 G6 H6 H7 D3 I8",
     ""),
    ("2026-11", "E5 D5 D6 C7 F4 C4 E6 C6 C5 E4 F3 B7 A8 A7 D7 E7 F5 F2 C8 B9 G4",
     ""),
    ("2026-11", "E5 F5 E6 E4 G6 D6 F6 D3 E7 C2 B1 D5 D4 F3 C3 G3 G7",
     ""),
    ("2026-11", "E5 F4 E6 E4 E7 E8 F6 D4 C4 G4 H4 H5 G5 I3 D8",
     ""),
    ("2026-11", "E5 F5 E6 E4 E7 E8 G6 F7 F6 D6 H6 I6 G5 F4 D8 C9 H4",
     ""),
    ("2026-11", "E5 E6 F5 D5 F6 C4 F7 F8 F4 F3 E4 D3 D4 C3 E3 C5 C7 C6 D6 C2",
     ""),
    ("2026-11", "E5 F4 E6 E4 E7 E8 D4 C3 F6 G7 D7 D8 F5 G4 D6 C8 F8 B8 A8 H4 I4 C5 G6 H6 C6",
     ""),
    ("2026-11", "E5 F6 G5 F5 F4 H6 G3 D6 H2 I1 G4 G6 E6 E4 H4 H7 G2 I8",
     ""),
    ("2026-11", "E5 C8 C3 E8 C5 E3 D4 F6 D5 F5 C4 C6 B3 E6 D6 D7 G4 B9",
     ""),
    ("2026-11", "E5 A9 D4 C9 F6 G7 B9 G5 G6 H6 F4 C3 D6 G3 E6 C6 E4 E3 G4 C4 H4",
     ""),
    ("2026-11", "E5 B8 F4 B6 G3 D6 F3 B4 E3 D3 H3 I3 D4 B2 E4 B5 B3 B7",
     ""),
    ("2026-11", "E5 F5 F4 E4 G5 G4 D6 E8 G3 C7 H2",
     ""),
    ("2026-11", "E5 F5 E6 D5 E4 E3 E7 E8 F4 D4 D6 G3 C7 B8 D7 B7 F7 G7 F6 B6 G6 H6 C6",
     ""),
    ("2026-11", "E5 E3 C3 D4 C5 D5 D6 C4 B4 A3 B6 C6 B3 E4 B5 A8 B7",
     ""),
    ("2026-11", "E5 F4 D6 E4 G4 F5 D4 D3 D2 C2 G6 B1",
     ""),
    ("2026-11", "D5 F5 G5 E5 D4 D6 F4 H6 E3 D2 E4 G4 E6 F7 C6 F3 F2 G1 B7 A8 C5 H5 B6",
     ""),
    ("2026-11", "E5 D4 F5 E4 G5 D5 F3 F4 H5 I5 C6 D6 D7 G4 H4 C4",
     ""),
    ("2026-11", "E5 E6 D5 F5 D6 F4 D7 D8 F6 D4 E8 E4 C4 D3 G6 G4 H4 C2 B1 H3 F7 I2",
     ""),
    ("2026-11", "E5 F4 F5 G5 D5 H6 I7 F6 C5 B5 G6 E7 H4 D8 C9 D3 E3 C4 E2 E4 A6 D4 B4 G4",
     ""),
    ("2026-11", "E5 E6 D5 F5 D6 F4 F6 G4 D4 G7 D3 D2 D7",
     ""),
    ("2026-11", "E5 E4 F4 D4 H2 G4 G3 D6 I1",
     ""),
    ("2026-11", "E5 D5 F5 E6 F7 F6 D6 D7 F4 C7 G3 H2 C8 E7 B7 D8 G5 C6 H5 I5 E3 H6 G6 E8 G4 G2 G7",
     ""),
    ("2026-11", "D3 E3 E5 D4 D5 C5 F2 C4 E4 C2 F3 C3 C6 C1",
     ""),
    ("2026-11", "E5 F4 D4 F6 D5 F5 F3 E4 D3 D2 D6 D7 E3 C3 G3 H3 C5 E6 B6 E2 F2",
     ""),
)
```

:::

::: details 项目源码 · tactics.py

<p class="nb-label">In [9]</p>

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

<p class="nb-label">In [10]</p>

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

<p class="nb-label">In [11]</p>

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

::: details 项目源码 · imitation.py

<p class="nb-label">In [12]</p>

```python
"""重建第 27 章真人组，保留纯策略模仿的掩码和批次。"""

import torch


def human_split():
    train_rows, test_rows, seen = [], [], set()
    check_openings([record for month, record, _ in GAMES if month < "2026-11"])
    for month, record, _ in GAMES:
        board = Board()
        for c in record.split():
            row = (encode(board), parse_move(c))
            key = canonical(board)
            if month < "2026-11":
                train_rows.append(row)
                seen.add(key)
            elif key not in seen:
                test_rows.append((*row, key))
            board.play(row[1])
    return train_rows, test_rows


def imitate(seed, rows):
    model = initialize(seed)
    x, y = torch.stack([r[0] for r in rows]), torch.tensor([r[1] for r in rows])
    gen = torch.Generator().manual_seed(314)
    batches = torch.randint(len(rows), (200, 64), generator=gen)
    opt = torch.optim.Adam(model.parameters(), lr=0.003)
    for idx in batches:
        scores = model(x[idx])[0].masked_fill(x[idx].sum(1).flatten(1).bool(), -torch.inf)
        loss = torch.nn.functional.cross_entropy(scores, y[idx])
        opt.zero_grad()
        loss.backward()
        opt.step()
    return model
```

:::

## 1. 固定起点和试卷

重建第 27 章真人组。每一轮新建 Adam，重置样本池，随机数由轮号确定。

<p class="nb-label">In [13]</p>

```python
from copy import deepcopy
from statistics import mean
from random import Random
import torch

train_rows, holdout = human_split()
quiz = puzzles(16, 280, diagonal=True)
fractions = batch_plan(1, 16)[0].tolist()
seen = set()


def advance(parent, step):
    student, pool, records = deepcopy(parent), [], []
    rng = Random(2025 + step)
    for _ in range(3):
        game, data = self_play(student, rng, budget=12)
        records.append(game.record())
        pool.extend(data)
        pos = Board()
        for a in game.moves:
            seen.add(canonical(pos))
            pos.play(a)
    check_openings(records)
    batches = [[int(f*len(pool)) for f in row] for row in fractions]
    history = fit(student, pool, batches)
    return student, mean(p+v for p, v in history), records


print("选版开局", len(DEV), "封存开局", len(FINAL))
```

```text
选版开局 8 封存开局 4
```

## 2. 冠军与候选者分开保存

每条路线从同一份第 1 轮候选版开始。一次挑战不通过，才会产生不同训练起点。

<p class="nb-label">In [14]</p>

```python
rounds = 4
runs, log = {}, {}
for seed in SEEDS:
    base = imitate(seed, train_rows)
    first = advance(base, 1)
    for route in ("续练", "回退"):
        champion = base
        runs[seed, route] = [(base, None)]
        for t in range(1, rounds+1):
            if t == 1:
                candidate, loss, records = first
            else:
                parent = candidate if route == "续练" else champion
                candidate, loss, records = advance(parent, t)
            pairs = paired(candidate, champion, DEV)
            passed = lower_bound(pairs) > 0.5
            if passed:
                champion = candidate
            log[seed, route, t] = (records, pairs, passed)
            runs[seed, route].append((candidate, loss))
        runs[seed, route, "champion"] = champion
print("第 1 轮对旧四开局", span(rate(paired(runs[s, "续练"][1][0], runs[s, "续练"][0][0], OPENINGS)) for s in SEEDS))
```

```text
第 1 轮对旧四开局 0.208 [0.000, 0.375]
```

## 3. 读四条曲线

每个时刻都打固定基准。把各路自弈见过的局面从真人试卷统一剔除。

<p class="nb-label">In [15]</p>

```python
test = [(x, a) for x, a, key in holdout if key not in seen]
xs, ys = torch.stack([x for x, _ in test]), torch.tensor([a for _, a in test])


@torch.no_grad()
def evaluate(net, base):
    scores = net(xs)[0].masked_fill(xs.sum(1).flatten(1).bool(), -torch.inf)
    hit = (scores.argmax(1) == ys).float().mean().item()
    return hit, accuracy(net, quiz), rate(paired(net, base, DEV))


curves = {}
for route in ("续练", "回退"):
    curves[route] = []
    paths = {s: [] for s in SEEDS}
    for t in range(rounds+1):
        stats, costs = [], []
        for s in SEEDS:
            path = runs[s, route]
            net, cost = path[t]
            stats.append(evaluate(net, path[0][0]))
            paths[s].append(stats[-1][-1])
            costs.append(cost)
        hit, tactic, score = zip(*stats)
        curves[route].append([mean(hit), mean(costs) if t else None, mean(tactic), mean(score)])
        print(route, t, "命中", span(hit), "损失", span(costs) if t else "未训练")
        print("战术", span(tactic), "对基准", span(score))
    for s, rates in paths.items():
        recovered = next((i for i, r in enumerate(rates) if r >= 0.5 and min(rates[:i+1]) < 0.5), None)
        print(route, s, "首次恢复", recovered)
chart = ("续练与回退 · 同一套开局上的四项指标", curves)
```

```text
续练 0 命中 0.106 [0.100, 0.116] 损失 未训练
战术 0.021 [0.021, 0.021] 对基准 0.500 [0.500, 0.500]
续练 1 命中 0.089 [0.069, 0.110] 损失 4.563 [4.443, 4.634]
战术 0.021 [0.021, 0.021] 对基准 0.500 [0.375, 0.688]
续练 2 命中 0.083 [0.060, 0.096] 损失 3.971 [3.847, 4.131]
战术 0.035 [0.000, 0.062] 对基准 0.250 [0.250, 0.250]
续练 3 命中 0.080 [0.071, 0.093] 损失 4.118 [3.976, 4.268]
战术 0.062 [0.042, 0.104] 对基准 0.333 [0.188, 0.500]
续练 4 命中 0.074 [0.060, 0.089] 损失 3.811 [3.404, 4.271]
战术 0.062 [0.000, 0.125] 对基准 0.438 [0.250, 0.562]
续练 7 首次恢复 4
续练 17 首次恢复 None
续练 27 首次恢复 3
回退 0 命中 0.106 [0.100, 0.116] 损失 未训练
战术 0.021 [0.021, 0.021] 对基准 0.500 [0.500, 0.500]
回退 1 命中 0.089 [0.069, 0.110] 损失 4.563 [4.443, 4.634]
战术 0.021 [0.021, 0.021] 对基准 0.500 [0.375, 0.688]
回退 2 命中 0.086 [0.078, 0.093] 损失 4.420 [4.131, 4.580]
战术 0.021 [0.000, 0.042] 对基准 0.208 [0.125, 0.250]
回退 3 命中 0.090 [0.087, 0.093] 损失 4.438 [4.083, 4.731]
战术 0.042 [0.021, 0.062] 对基准 0.292 [0.188, 0.438]
回退 4 命中 0.082 [0.077, 0.093] 损失 4.369 [3.910, 4.603]
战术 0.021 [0.000, 0.042] 对基准 0.396 [0.188, 0.688]
回退 7 首次恢复 None
回退 17 首次恢复 4
回退 27 首次恢复 None
```

## 4. 重读固定的价值标签

按 11 月黑白行动方的实际赛果检查误差。只用来描述这批棋谱。

<p class="nb-label">In [16]</p>

```python
records_by_side = {}
for month, record, _ in GAMES:
    if month == "2026-11":
        b = Board()
        result = Board.from_record(record).result
        for c in record.split():
            key = canonical(b)
            records_by_side.setdefault(key, []).append(b.turn * result)
            b.play(parse_move(c))
fixed = [(x, q) for x, _, key in holdout if key not in seen
         for q in [mean(records_by_side[key])]]
xx, zz = torch.stack([x for x, _ in fixed]), torch.tensor([v for _, v in fixed]).float()
for t in (0, rounds):
    preds = []
    for s in SEEDS:
        net = runs[s, "续练"][t][0]
        with torch.no_grad():
            logits, v = net(xx)
            legal = logits.masked_fill(xx.sum(1).flatten(1).bool(), -torch.inf)
            top = (legal.topk(5).indices == ys[:, None]).any(1).float().mean()
            ce = torch.nn.functional.cross_entropy(legal, ys)
            preds.append((top.item(), ce.item(), (v-zz).square().mean().item()))
        if s == 7:
            for mask in (v < 0, v >= 0):
                if mask.any():
                    print(t, "分箱", int(mask.sum()), "估计与实测 %.3f %.3f" % (v[mask].mean(), zz[mask].mean()))
    print(t, "前五 / 交叉熵 / 价值误差", *map(span, zip(*preds)))
```

```text
0 分箱 18 估计与实测 -0.058 0.222
0 分箱 544 估计与实测 0.323 0.026
0 前五 / 交叉熵 / 价值误差 0.329 [0.320, 0.340] 3.582 [3.559, 3.604] 1.105 [1.058, 1.182]
4 分箱 222 估计与实测 -0.308 -0.072
4 分箱 340 估计与实测 0.349 0.100
4 前五 / 交叉熵 / 价值误差 0.286 [0.272, 0.294] 3.934 [3.805, 4.060] 1.116 [1.055, 1.234]
```

## 5. 最后才打开新开局

报告全部晋级轮号，冠军固定后才使用封存题。没有晋级也要保留。

<p class="nb-label">In [17]</p>

```python
for route in curves:
    scores = []
    for s in SEEDS:
        passed = [t for t in range(1, rounds+1) if log[s, route, t][2]]
        base = runs[s, route][0][0]
        champion = runs[s, route, "champion"]
        scores.append(rate(paired(champion, base, FINAL)))
        print(route, s, "晋级", passed)
    print(route, "最终冠军对基准", span(scores))
```

```text
续练 7 晋级 []
续练 17 晋级 [1]
续练 27 晋级 []
续练 最终冠军对基准 0.417 [0.250, 0.500]
回退 7 晋级 []
回退 17 晋级 [1]
回退 27 晋级 []
回退 最终冠军对基准 0.417 [0.250, 0.500]
```

[返回正文](/tinyzero/beyond-imitation) · [全书目录](/tinyzero/)
