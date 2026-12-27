from copy import deepcopy
import json
from pathlib import Path
import pytest
from tinyzero import Board
from tinyzero.arena import canonical
from tinyzero.tactics import puzzles, answers, remap, transform
from tinyzero.local import new_session, train_game, restore_champion, select_version
from tinyzero.portable import read_model

RECORD = "A1 F9 B1 H7 C1 I5 D1 C6 E1"


def session():
    path = Path(__file__).resolve().parents[1] / "models/initial.json"
    return new_session(read_model(path.read_text()))


def test_tactics():
    bank = puzzles(8, 42)
    assert len({canonical(b) for b, _ in bank}) == 24
    for b, a in bank:
        for k in range(8):
            other = remap(b, lambda m: transform(m, k))
            assert canonical(other) == canonical(b)
            assert answers(other)[1] == [transform(a, k)]


def test_no_partial_or_duplicate_game():
    state = session()
    old = deepcopy(state)
    with pytest.raises(ValueError):
        train_game(state, "human", "A1")
    assert state == old
    train_game(state, "human", RECORD)
    assert len(state["main"]["pool"]) == 5
    assert state["main"]["weights"] != state["champion"]["weights"]
    with pytest.raises(ValueError):
        train_game(state, "human", RECORD.lower())
    restore_champion(state)
    assert state["main"] == old["main"]
    assert state["round"] == 1 and state["used"] == [RECORD]


def test_independent_and_resumable():
    state = session()
    train_game(state)
    assert state["rival"] == state["champion"]
    restored = json.loads(json.dumps(state))
    for s in (state, restored):
        train_game(s, "dual")
        assert s["rival"] != s["champion"]
        assert Board.from_record(s["last"]["record"]).result == s["last"]["result"]
    assert json.dumps(state) == json.dumps(restored)


def test_identical_challenger_stays_out():
    state = session()
    match = select_version(state)
    assert not match["passed"] and match["points"] == 4
    for g in match["games"]:
        assert g["result"] == Board.from_record(g["record"]).result * g["side"]
