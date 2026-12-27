"""标准库游戏测试之外的搜索、训练和部署检查。"""

import json
from random import Random

import pytest
from tinyzero import Board, format_move
from tinyzero.match import PUZZLE, RACE, browser_turn
from tinyzero.search import search, visits, backup, Node, rollout


def test_uct_expansion_and_signs():
    board = Board.from_record(PUZZLE)
    root = search(board, 73)
    assert all(child.n == 1 for child in root.children.values())
    assert board.record() == PUZZLE and sum(visits(root)) == pytest.approx(1)
    nodes = [Node(), Node(), Node()]
    backup(nodes, -1)
    assert [n.q for n in nodes] == [-1, 1, -1]


def test_terminal_shortcut():
    board = Board.from_record(RACE)
    def only_root(b):
        assert b.record() == RACE
        return [float(i == 4) for i in range(81)], -1
    tree = search(board, 4, only_root)
    assert tree.q == 1 and tree.children[4].q == -1
    board.play(4)
    assert rollout(board, Random(0)) == 1
    with pytest.raises(ValueError):
        search(board, 1)


def test_training():
    torch = pytest.importorskip("torch")
    from tinyzero.network import initialize, encode
    from tinyzero.training import self_play, train
    from tinyzero.arena import check_split
    model = initialize()
    game, samples = self_play(model, Random(2026))
    replay = Board()
    for m, (x, pi, z) in zip(game.moves, samples, strict=True):
        assert z == replay.turn * game.result and torch.equal(encode(replay), x)
        assert sum(pi) == pytest.approx(1) and pi[m] > 0
        assert all(pi[k] == 0 for k in replay.moves)
        replay.play(m)
    new, history = train()
    check_split(history)
    assert not torch.equal(model.policy.weight, new.policy.weight)
    assert history[0][0][0] == game.record()


def test_export():
    pytest.importorskip("torch")
    from tinyzero.network import initialize
    from tinyzero.portable import read_model, portable_predict
    model = initialize()
    data = {"format": "tinyzero-1", "weights": {k: v.tolist() for k, v in model.state_dict().items()}}
    params = read_model(json.dumps(data))
    for record in ("", PUZZLE, PUZZLE + " D4", RACE + " I9"):
        board = Board.from_record(record)
        p, v = model.predict(board)
        q, w = portable_predict(params, board)
        assert p == pytest.approx(q, abs=1e-6)
        assert v == pytest.approx(w, abs=1e-6)
        assert all(q[m] == 0 for m in board.moves)
        if board.turn == -1:
            assert browser_turn(record, "custom", params)["reply"] == format_move(q.index(max(q)))
    assert browser_turn(RACE + " E1", "custom", params)["reply"] is None
    for bad in (False, float("nan"), 2000):
        data["weights"]["policy.bias"][0] = bad
        with pytest.raises(ValueError):
            read_model(json.dumps(data))


def test_guided_choice_and_visit_tie():
    from tinyzero.search import select, best
    parent = Node()
    parent.n = 8
    first, second = Node(0.2), Node(0.1)
    parent.children = {41: first, 4: second}
    first.n, first.w = 2, 0.2
    # 根视角第一条边得 -0.1 + 0.28，第二条边得 0 + 0.42。
    assert select(parent, True, 1.4) == 4
    first.w = -0.4
    assert select(parent, True, 1.4) == 41
    first.n = second.n = 4
    assert best(visits(parent)) == 4


def test_arena_rejects_unknown_opponent():
    from tinyzero.arena import arena
    with pytest.raises(ValueError, match="old"):
        arena(None, None, "typo")


def test_loss_gradients_and_mask():
    torch = pytest.importorskip("torch")
    from tinyzero.network import encode, losses, masked
    x = torch.stack([encode(Board.from_record(PUZZLE)), encode(Board())])
    logits = torch.zeros(2, 81, requires_grad=True)
    values = torch.zeros(2, requires_grad=True)
    pi = torch.zeros_like(logits)
    pi[0, 41] = 1
    pi[1, [36, 41]] = 0.5
    z = torch.tensor([-1., 1.])
    p, v = losses(lambda states: (logits, values), x, pi, z)
    (p + v).backward()
    assert torch.allclose(logits.grad, (logits.detach().softmax(1) - pi) / 2)
    assert torch.allclose(values.grad, values.detach() - z)
    probs = masked(logits.detach(), x)
    assert probs[0, 36] == 0 and logits.grad[0, 36] > 0
    assert probs[0, 41].item() == pytest.approx(1 / 73)
    assert probs[1, 41].item() == pytest.approx(1 / 81)


def test_paired_scores():
    from tinyzero.arena import arena, OPENINGS

    class FirstEmpty:
        def predict(self, board):
            move = board.legal_moves()[0]
            return [int(m == move) for m in range(81)], 0

    games = []
    w, d, l = arena(FirstEmpty(), FirstEmpty(), "old", games)
    assert w == l and w + d + l == 2 * len(OPENINGS)
    for opening in OPENINGS:
        black, white = [g for g in games if g["opening"] == opening]
        assert (black["side"], white["side"]) == (1, -1)
        assert black["record"] == white["record"]
        assert black["score"] == -white["score"] == Board.from_record(black["record"]).result
