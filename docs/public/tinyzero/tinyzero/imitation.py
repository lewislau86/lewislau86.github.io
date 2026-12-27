"""重建第 27 章真人组，保留纯策略模仿的掩码和批次。"""

import torch
from .board import Board, parse_move
from .human_data import GAMES
from .arena import canonical
from .network import initialize, encode
from .contest import check_openings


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
