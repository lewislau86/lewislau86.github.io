---
title: "TinyZero 第 32 章 · 关掉网页，明天接着练（Notebook 在线预览）"
pageClass: tinyzero-course
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/package-tinyzero.py 生成，请勿手改。 -->

::: tip 这是 Notebook 的只读预览
[返回正文](/tinyzero/browser-training) · [在 Colab 中运行](https://colab.research.google.com/github/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/browser-training.ipynb) · <a href="/tinyzero/notebooks/browser-training.ipynb" download>下载 .ipynb</a> · <a href="/tinyzero/standalone/browser-training.py" download>下载独立 .py</a> · [在 GitHub 上查看](https://github.com/lewislau86/lewislau86.github.io/blob/master/docs/public/tinyzero/notebooks/browser-training.ipynb)

点「打开实验室」编辑并下载副本。运行请用 Colab 或装有 PyTorch 的本地 Jupyter。
:::

# TinyZero 第 32 章 · 关掉网页，明天接着练

[返回正文](/tinyzero/browser-training) · Python 3.10+ 和 PyTorch，CPU 即可。前面的项目源码格提供完整定义。首次从头运行，随后跳到编号实验格改动。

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

::: details 项目源码 · portable.py

<p class="nb-label">In [8]</p>

```python
"""网页使用的标准库前向计算，只接受固定结构的 JSON 数值。"""

import json
import math


def read_model(text):
    data = json.loads(text)
    if data.get("format") != "tinyzero-1":
        raise ValueError("请选择第 12 章导出的模型")
    params = data["weights"]
    for name, rows, cols in (("shared", 32, 162), ("policy", 81, 32), ("value", 1, 32)):
        weights, bias = params[name + ".weight"], params[name + ".bias"]
        if not isinstance(weights, list) or len(weights) != rows:
            raise ValueError("权重行数错误")
        for row, size in [(bias, rows)] + [(w, cols) for w in weights]:
            if not isinstance(row, list) or len(row) != size:
                raise ValueError("权重维度错误")
            if any(type(x) not in (int, float) or not -1000 <= x <= 1000 for x in row):
                raise ValueError("参数超出范围")
    return params


def portable_predict(params, board):
    def linear(name, inputs):
        weights = params[name + ".weight"]
        bias = params[name + ".bias"]
        return [b + sum(w * x for w, x in zip(row, inputs))
                for row, b in zip(weights, bias)]

    legal = board.legal_moves()
    if not legal:
        raise ValueError("终局无需网络预测")
    x = [0] * 162
    for i, move in enumerate(board.moves):
        side = 1 if i % 2 == 0 else -1
        x[move + 81 * int(side != board.turn)] = 1
    h = [max(0, y) for y in linear("shared", x)]
    logits = linear("policy", h)
    peak = max(logits[m] for m in legal)
    p = [0.0] * 81
    for m in legal:
        p[m] = math.exp(logits[m] - peak)
    total = sum(p)
    return [v / total for v in p], math.tanh(linear("value", h)[0])
```

:::

::: details 项目源码 · local.py

<p class="nb-label">In [9]</p>

```python
"""浏览器和 Python 共用的单局训练器，只依赖标准库。"""

from copy import deepcopy
from random import Random
import math

def learner(weights):
    return {"weights": deepcopy(weights), "momentum": {}, "pool": []}


def new_session(weights):
    return {"version": 1, "round": 0, "main": learner(weights), "rival": learner(weights),
            "champion": learner(weights), "title": 0, "used": [], "last": None}


def gradients(weights, sample):
    record, pi, z = sample
    board = Board.from_record(record)
    p, value = portable_predict(weights, board)
    active = [m + 81 * (i % 2 != len(board.moves) % 2) for i, m in enumerate(board.moves)]
    h = [max(0., b + sum(row[j] for j in active))
         for row, b in zip(weights["shared.weight"], weights["shared.bias"])]
    dp = [a - b for a, b in zip(p, pi)]
    dv = 0. if z is None else 2*(value-z)*(1-value**2)
    dh = [(sum(d*row[j] for d, row in zip(dp, weights["policy.weight"]))
           + dv*weights["value.weight"][0][j]) if u > 0 else 0. for j, u in enumerate(h)]
    shared = [[0.]*162 for _ in h]
    for j in active:
        for i, d in enumerate(dh):
            shared[i][j] = d
    return {"policy.bias": dp, "policy.weight": [[d*u for u in h] for d in dp],
            "value.bias": [dv], "value.weight": [[dv*u for u in h]],
            "shared.bias": dh, "shared.weight": shared}


def update(agent, samples, lr=0.04):
    weights, momentum = agent["weights"], agent["momentum"]
    batch = [gradients(weights, row) for row in samples]
    for key, values in weights.items():
        rows = values if key.endswith(".weight") else [values]
        velocity = momentum.setdefault(key, [[0.]*len(row) for row in rows])
        for i, row in enumerate(rows):
            gs = [g[key][i] if key.endswith(".weight") else g[key] for g in batch]
            for j, col in enumerate(zip(*gs)):
                v = 0.8*velocity[i][j] + sum(col)/len(col)
                velocity[i][j] = v
                row[j] -= lr*v


def train_pool(agent, samples, rng):
    agent["pool"] = (agent["pool"] + samples)[-96:]
    for _ in range(3):
        update(agent, rng.choices(agent["pool"], k=4))


def train_game(state, mode="self", record=""):
    rng = Random(3100 + state["round"])
    main, rival = state["main"], state["rival"]
    data = [[], []]
    if mode == "human":
        game = Board.from_record(record)
        if game.result is None or game.record() in state["used"]:
            raise ValueError("请使用一盘尚未学习的完整棋谱")
        b = Board()
        for m in game.moves:
            if b.turn == 1:
                data[0].append((b.record(), [float(i == m) for i in range(81)], None))
            b.play(m)
        state["used"].append(b.record())
        info = {"source": "human", "action": format_move(game.moves[-1])}
    else:
        if mode not in ("self", "dual"):
            raise ValueError("未知训练方式")
        game = Board()
        while game.result is None:
            who = (len(game.moves) + state["round"]) % 2 if mode == "dual" else 0
            net = (main, rival)[who]["weights"]
            root = search(game, 4, lambda b: portable_predict(net, b), seed=rng.randrange(2**31))
            pi = visits(root)
            action = rng.choices(range(81), weights=pi)[0]
            info = {"source": mode, "action": format_move(action),
                    "prior": root.children[action].prior, "votes": root.children[action].n}
            data[who].append((game.record(), pi, game.turn))
            game.play(action)
        data = [[(s, p, side*game.result) for s, p, side in rows] for rows in data]
    for agent, samples in zip((main, rival), data):
        if samples:
            train_pool(agent, samples, rng)
    state["round"] += 1
    state["last"] = dict(info, record=game.record(), result=game.result)


QUALIFY = ("E6 C3 F6 F4", "C6 F6 G5 D7", "F5 B2 G7 F6", "F3 D5 F6 H4")
AUDIT = ("B4 C6 D3 F6", "D5 E6 B6 G4", "G5 E4 D6 A9", "F4 G3 E7 C6")


def challenge(candidate, champion, openings=QUALIFY):
    games = []
    for start in openings:
        for side in (1, -1):
            b = Board.from_record(start)
            while b.result is None:
                agent = candidate if b.turn == side else champion
                b.play(best(portable_predict(agent["weights"], b)[0]))
            games.append(dict(record=b.record(), side=side, result=side*b.result))
    points = sum((1+g["result"])/2 for g in games)
    return {"points": points, "games": games, "passed": points > len(games)/2}


def select_version(state):
    result = challenge(state["main"], state["champion"])
    if result["passed"]:
        state["champion"] = deepcopy(state["main"])
        state["title"] = state["round"]
    state["evaluation"] = dict(result, round=state["round"])
    return result


def restore_champion(state):
    state["main"] = deepcopy(state["champion"])
```

:::

## 1. 把第九手写成一个小批

一个样本只需原棋谱、合法分布和行动方回报。两个样本分别从黑白视角看。

<p class="nb-label">In [10]</p>

```python
import json
from copy import deepcopy
import torch

net = initialize(7)
weights = {k: v.tolist() for k, v in net.state_dict().items()}
start = "C3 B5 E3 C5 G7 D5 A5 E5"
samples = [(s, [float(i == parse_move(a)) for i in range(81)], z)
           for s, a, z in ((start, "D4", -1), (start+" D4", "F5", 1))]
agent = learner(weights)
update(agent, samples)
print("批大小", len(samples), "参数组", len(agent["momentum"]))
```

```text
批大小 2 参数组 6
```

## 2. 用自动求导核对每个数

PyTorch 同样在合法点归一化，用目标动作下标避开零乘负无穷。

<p class="nb-label">In [11]</p>

```python
x = torch.stack([encode(Board.from_record(s)) for s, _, _ in samples])
logits, value = net(x)
scores = logits.masked_fill(x.sum(1).flatten(1).bool(), -torch.inf)
target = torch.tensor([pi.index(1.) for _, pi, _ in samples])
z = torch.tensor([r for _, _, r in samples]).float()
loss = torch.nn.functional.cross_entropy(scores, target) + (value-z).square().mean()
loss.backward()
torch.optim.SGD(net.parameters(), lr=0.04, momentum=0.8).step()
errors = {k: (v-torch.tensor(agent["weights"][k])).abs().max().item()
          for k, v in net.state_dict().items()}
assert max(errors.values()) < 1e-6
print("六组最大绝对误差均小于 0.000001")
```

```text
六组最大绝对误差均小于 0.000001
```

## 3. 断点恢复对照

序列化整份状态再继续一盘。另一路只保留权重和轮号，使用同一随机种子。

<p class="nb-label">In [12]</p>

```python
state = new_session(weights)
train_game(state)
resumed = json.loads(json.dumps(state))
only = new_session(state["main"]["weights"])
only["round"] = state["round"]
for run in (state, resumed, only):
    train_game(run)
assert json.loads(json.dumps(state)) == json.loads(json.dumps(resumed))
print("恢复后轮次", resumed["round"], "完整状态一致")
print("只恢复权重仍一致", only["main"]["weights"] == state["main"]["weights"])
print("候选池", len(state["main"]["pool"]), "仅权重池", len(only["main"]["pool"]))
chart = ("第二盘结束后 · 经验池中保留的决策数", [("完整恢复", len(resumed["main"]["pool"])),
                                         ("只读权重", len(only["main"]["pool"]))])
```

```text
恢复后轮次 2 完整状态一致
只恢复权重仍一致 False
候选池 96 仅权重池 55
```

[返回正文](/tinyzero/browser-training) · [全书目录](/tinyzero/)
