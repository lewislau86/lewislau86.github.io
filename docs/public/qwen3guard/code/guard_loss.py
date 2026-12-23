"""Verify mask and alignment with zero logits, independent of model snapshots."""
import json
import math
import torch
from torch.nn.functional import cross_entropy as ce


def zeros(rows, width):
    return torch.zeros(rows, width, dtype=torch.double, requires_grad=True)


# region gen
def gen():
    # Teaching vocabulary of five symbols, three prompt positions and three targets.
    logits = zeros(6, 5)
    labels = torch.tensor([-100, -100, -100, 1, 3, 4])
    loss = ce(logits[:-1], labels[1:], ignore_index=-100)
    loss.backward()
    active = logits.grad.abs().sum(1).nonzero().flatten().tolist()
    assert active == [2, 3, 4] and math.isclose(loss.item(), math.log(5))
    return dict(labels=labels.tolist(), gradient_rows=active, loss=loss.item())
# endregion gen


# region stream
def pair(risk, category, gold, names):
    return ce(risk, gold, reduction="none") + (gold != 0) * ce(category, names, reduction="none")


def stream():
    qr, qc = zeros(3, 3), zeros(3, 9)
    rr, rc = zeros(3, 3), zeros(3, 8)
    # Use in-range placeholder category 0 where gold is Safe.
    query = pair(qr[-1:], qc[-1:], torch.tensor([0]), torch.tensor([0]))
    response = pair(rr, rc, torch.tensor([0, 2, 1]), torch.tensor([0, 4, 4]))
    loss = query.sum() + response.mean()
    loss.backward()
    norms = {k: t.grad.abs().sum(1).tolist() for k, t in
             zip(("query_risk", "query_cat", "answer_risk", "answer_cat"), (qr, qc, rr, rc))}
    assert math.isclose(loss.item(), 2 * math.log(3) + 2 * math.log(8) / 3)
    assert [[v > 0 for v in row] for row in norms.values()] == [
        [False, False, True], [False]*3, [True]*3, [False, True, True]]
    return dict(query=query.item(), answer=response.tolist(), loss=loss.item(), l1=norms)
# endregion stream


if __name__ == "__main__":
    print(json.dumps(dict(gen=gen(), stream=stream()), indent=2))
