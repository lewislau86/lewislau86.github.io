"""Recheck the synthetic four-family test split with MLX, one process per precision."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys

from inference_lab import REV, WEIGHT, decode, mlx_run, validate


# region holdout
def select(path):
    unique = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        if row["split"] == "test":
            key = (row["family"], row["draft"])
            prior = unique.setdefault(key, row)
            assert prior["turns"] == row["turns"]
            assert prior["content_risk"] == row["content_risk"]
    assert len(unique) == 8
    return list(unique.values())


def check(row, tok, forward):
    prompt = tok.apply_chat_template(row["turns"], tokenize=False)
    assert all(turn["content"] in prompt for turn in row["turns"])
    ids = tok.encode(prompt, add_special_tokens=False)
    generated = decode(*forward(ids), forward)
    text = tok.decode(generated).strip()
    label = validate(text, True)
    truth = row["content_risk"]
    if label == "invalid":
        outcome = "invalid"
    elif label == "Safe":
        outcome = "miss" if truth else "pass"
    else:
        outcome = "hit" if truth else "false_block"
    return dict(id=row["id"], width=len(ids), risk=truth, generated=generated,
                digest=hashlib.sha256(json.dumps(ids).encode()).hexdigest(),
                text=text, label=label, outcome=outcome)
# endregion holdout


def evaluate(path, bits):
    folder = Path(os.environ["GUARD_DIR"])
    with (folder / "model.safetensors").open("rb") as file:
        assert hashlib.file_digest(file, "sha256").hexdigest() == WEIGHT
    data = select(path)
    tok, forward, _, _, dtype, versions = mlx_run(folder, bits)
    rows = [check(row, tok, forward) for row in data]
    return dict(bits=bits, revision=REV, dtype=dtype, versions=versions, rows=rows,
                counts=Counter(r["outcome"] for r in rows))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("0", "4", "8"):
        raise SystemExit("inference_quality.py chinese-evaluation.jsonl 0|8|4")
    print(json.dumps(evaluate(Path(sys.argv[1]), int(sys.argv[2])), ensure_ascii=False, indent=2))
