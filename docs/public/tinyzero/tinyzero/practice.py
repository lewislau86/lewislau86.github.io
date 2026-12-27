"""固定抽样计划，区分已知落点和未知胜负。"""

import torch
from .network import encode, losses
from .search import best, search, visits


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
