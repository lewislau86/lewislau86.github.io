"""Compare two readouts of one untrained causal Transformer on CPU."""
import torch
from torch import nn

VOCAB = ("存", "草", "稿", "转", "交", "撤", "回", "判", "甲", "乙")
LABELS = ("甲", "乙")


# region backbone
class TinyGuard(nn.Module):
    def __init__(self):
        super().__init__()
        self.embedding = nn.Embedding(len(VOCAB), 8)
        self.position = nn.Embedding(16, 8)
        self.layer = nn.TransformerEncoderLayer(
            d_model=8, nhead=2, dim_feedforward=16, dropout=0.0, batch_first=True)
        self.lm = nn.Linear(8, len(VOCAB), bias=False)
        self.classifier = nn.Linear(8, len(LABELS), bias=False)

    def forward(self, text):
        ids = torch.tensor([[VOCAB.index(t) for t in text]])
        n = ids.size(1)
        h = self.embedding(ids) + self.position(torch.arange(n))
        mask = torch.ones(n, n, dtype=torch.bool).triu(1)
        return self.layer(h, src_mask=mask)
# endregion backbone


# region readouts
@torch.inference_mode()
def compare(net, text):
    states = net(text)
    by_step = net.classifier(states)
    for i in range(1, len(text) + 1):
        partial = net.classifier(net(text[:i]))[0, -1]
        torch.testing.assert_close(partial, by_step[0, i - 1], atol=1e-5, rtol=1e-5)

    after_marker = net(text + "判")
    torch.testing.assert_close(states, after_marker[:, :-1], atol=1e-5, rtol=1e-5)
    logits = net.lm(after_marker[:, -1])
    allowed = [VOCAB.index(label) for label in LABELS]
    token = LABELS[logits[0, allowed].argmax().item()]
    labels = "".join(LABELS[i] for i in by_step[0].argmax(-1).tolist())
    print(text, "逐位置", list(by_step.shape), labels,
          "末位词表", list(logits.shape), "限选", token)
    return labels
# endregion readouts


if __name__ == "__main__":
    torch.manual_seed(17)
    net = TinyGuard().eval()
    short = "存草稿转交"
    first = compare(net, short)
    second = compare(net, short + "撤回")
    assert second.startswith(first)
    print("各前缀与整段对应位置相符，追加两个字后前五处输出不变")
