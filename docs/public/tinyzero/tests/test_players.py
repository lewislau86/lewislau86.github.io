import pytest

from tinyzero import BLACK, WHITE, Board, RandomPlayer, RulePlayer, format_move, parse_move
from tinyzero.__main__ import PUZZLE, main, play


def test_only_one_defense():
    board = Board.from_record(PUZZLE)
    assert board.winning_moves(BLACK) == []
    assert board.winning_moves(WHITE) == [parse_move("F5")]
    safe = []
    for move in board.legal_moves():
        board.play(move)
        if not board.winning_moves(WHITE):
            safe.append(move)
        board.undo()
    assert safe == [parse_move("F5")]
    assert RulePlayer().choose(board) == safe[0]
    assert board.record() == PUZZLE


def test_win_before_defending():
    board = Board.from_record("A1 A2 B1 B2 C1 C2 D1 D2")
    assert format_move(RulePlayer().choose(board)) == "E1"


def test_reproducible_random_game():
    def record(seed):
        player = RandomPlayer(seed)
        board = Board()
        while board.result is None:
            board.play(player.choose(board))
        for opponent in (player, RulePlayer()):
            with pytest.raises(ValueError):
                opponent.choose(board)
        return board.record()
    assert record(42) == record(42)


def test_cli_undo_save_load(monkeypatch, tmp_path, capsys):
    path = tmp_path / "my game.txt"
    commands = iter(["random", "rule", "F5", "undo", f"save {path}", "D4",
                     f"save {path}", "quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))
    board = Board.from_record(PUZZLE)
    play(board, "rule", 42)
    assert board.result == WHITE
    assert path.read_text().strip() == PUZZLE
    monkeypatch.setattr("sys.argv", ["tinyzero", "--load", str(path), "--replay"])
    main()
    output = capsys.readouterr().out
    assert "第 8 手" in output and "对手落在 F5" in output


def test_cli_undo_after_human_wins(monkeypatch):
    commands = iter(["E1", "undo", "quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(commands))
    board = Board.from_record("A1 A2 B1 B2 C1 C2 D1 D2")
    before = board.moves
    play(board, "rule", 42)
    assert board.result is None and board.moves == before


def test_browser_and_terminal_use_same_rules():
    from tinyzero.match import RACE, browser_turn

    loss = browser_turn(PUZZLE + " D4", "rule")
    assert loss == {"reply": "F5", "result": WHITE, "line": "B5 C5 D5 E5 F5".split()}
    win = browser_turn(RACE + " E1", "rule")
    assert win == {"reply": None, "result": BLACK, "line": "A1 B1 C1 D1 E1".split()}
    assert browser_turn(PUZZLE + " F5", "rule")["result"] is None
    with pytest.raises(ValueError):
        browser_turn(PUZZLE, "rule")
