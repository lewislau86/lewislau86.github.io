from random import Random

import pytest

from tinyzero import BLACK, WHITE, Board, format_move, parse_move


def test_index_roundtrip():
    board = Board()
    assert board.turn == BLACK
    assert board.legal_moves() == list(range(81))
    assert [format_move(i) for i in (0, 41, 80)] == ["A1", "F5", "I9"]
    for move in board.legal_moves():
        assert parse_move(format_move(move).lower()) == move


@pytest.mark.parametrize("coord", ["A0", "A10", "J1", "E-2", "1A", "A 1", ""])
def test_bad_coordinates(coord):
    with pytest.raises(ValueError):
        parse_move(coord)


@pytest.mark.parametrize("move", [-1, 81, 1.5, False, "A1"])
def test_bad_action_does_not_change_board(move):
    board = Board()
    with pytest.raises(ValueError):
        board.play(move)
    assert not board.moves
    assert board.turn == BLACK


@pytest.mark.parametrize("record, winner", [
    ("A1 A2 B1 B2 C1 C2 D1 D2 E1", BLACK),
    ("A1 I5 C1 I6 E1 I7 G1 I8 B1 I9", WHITE),
    ("A1 A2 B2 B3 C3 C4 D4 D5 E5", BLACK),
    ("I1 A2 H2 B3 G3 C4 F4 D5 E5", BLACK),
    ("A9 A1 B9 B1 C9 C1 E9 E1 F9 F1 D9", BLACK),  # 补在中间连成六子
])
def test_win_undo_and_replay(record, winner):
    board = Board.from_record(record)
    assert board.result == winner
    assert not board.legal_moves()
    with pytest.raises(ValueError, match="结束"):
        board.play(parse_move("I2"))
    last = board.undo()
    assert board.turn == winner and board.result is None
    assert last in board.winning_moves(winner)
    board.play(last)
    assert board.record() == record and board.result == winner


def test_draw_on_full_board():
    # 每行黑黑白白周期重复，相邻行平移两列。
    black = [i for i in range(81) if (i % 9 + 2 * (i // 9)) % 4 < 2]
    white = [i for i in range(81) if i not in black]
    board = Board()
    for b, w in zip(black, white):
        board.play(b)
        board.play(w)
    board.play(black[-1])
    assert board.result == 0 and not board.legal_moves()
    board.undo()
    assert board.result is None and board.legal_moves() == [black[-1]]


def test_immutable_snapshot_and_record_validation():
    board = Board.from_record("a1\nB2")
    snapshot = board.cells
    board.play(2)
    assert snapshot[0, 2] == 0
    snapshot[0, 0] = WHITE
    assert board.cells[0, 0] == BLACK
    with pytest.raises(ValueError, match="第 3 手"):
        Board.from_record("A1 B2 A1")
    with pytest.raises(ValueError, match="第 10 手"):
        Board.from_record("A1 A2 B1 B2 C1 C2 D1 D2 E1 F1")
    with pytest.raises(ValueError):
        Board().undo()


def test_end_detection_against_all_five_cell_windows():
    # 独立枚举所有五格窗口，不调用棋盘的双向计数函数。
    windows = []
    for r in range(9):
        for c in range(9):
            for dr, dc in [(0, 1), (1, 0), (1, 1), (1, -1)]:
                if 0 <= r + 4*dr < 9 and 0 <= c + 4*dc < 9:
                    windows.append([9*(r+i*dr)+c+i*dc for i in range(5)])
    assert len(windows) == 140
    for seed in range(20):
        order = list(range(81))
        Random(seed).shuffle(order)
        board = Board()
        for move in order:
            side = board.turn
            board.play(move)
            values = board.cells.ravel()
            win = any(all(values[i] == side for i in window) for window in windows)
            expected = side if win else (0 if len(board.moves) == 81 else None)
            assert board.result == expected
            if expected is not None:
                break
