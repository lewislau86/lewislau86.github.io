# %% 四个学生，共用一份答案
# 导读：输入仍是两层棋盘。局部卷积和残差块共享位置上的权重，注意力加入可学习位置。
# region step1
from time import perf_counter
from statistics import mean
import torch
from torch import nn
from tinyzero import Board
from tinyzero.metrics import SEEDS, span
from tinyzero.network import TinyNet, initialize, encode
from tinyzero.tactics import puzzles, answers, remap, transform
from tinyzero.practice import fit, schedule, one_hot, accuracy
from tinyzero.search import best

class Spatial(TinyNet):
    def __init__(self, kind):
        nn.Module.__init__(self)
        self.kind = kind
        if kind == "注意力":
            self.embed = nn.Linear(2, 24)
            self.pos = nn.Parameter(torch.randn(1, 81, 24)*0.02)
            self.block = nn.TransformerEncoderLayer(24, 4, 64, dropout=0., batch_first=True)
        else:
            self.embed = nn.Conv2d(2, 20, 3, padding=1)
            self.block = nn.Sequential(nn.Conv2d(20, 20, 3, padding=1), nn.ReLU(),
                                       nn.Conv2d(20, 20, 3, padding=1))
        width = 24 if kind == "注意力" else 20
        self.policy = nn.Linear(width, 1)
        self.value = nn.Linear(width, 1)

    def forward(self, x):
        if self.kind == "注意力":
            h = self.block(self.embed(x.flatten(2).transpose(1, 2)) + self.pos)
        else:
            start = self.embed(x).relu()
            h = self.block(start)
            if self.kind == "残差":
                h = h + start
            h = h.relu().flatten(2).transpose(1, 2)
        return self.policy(h).squeeze(-1), self.value(h.mean(1)).tanh().squeeze(-1)


train_items = puzzles(64, 260, ("进攻",))
exam = puzzles(20, 261, ("进攻",), diagonal=True)
data = [(encode(b), one_hot(a), 1) for b, a in train_items]
plan = schedule(len(data), 80)
print("训练", len(data), "测试", len(exam))
# endregion step1

# %% 做四种扰动
# 导读：平移时只取不出界的局面。加一黑一白后重新检查裁判，保留唯一胜点未变的样本。
# region step2
def probes():
    for b, a in exam:
        for label, k in (("旋转", 1), ("镜像", 4)):
            fn = lambda m: transform(m, k)
            yield label, b, remap(b, fn), fn(a), list(map(fn, range(81)))
        if all(m%9 < 8 for m in (*b.moves, a)):
            other = remap(b, lambda m: m+1)
            if answers(other)[1] == [a+1]:
                yield "右移", b, other, a+1, None
        other = Board.from_record(b.record())
        for m in other.legal_moves():
            if m != a:
                other.play(m)
                if other.turn == 1:
                    break
        if answers(other) == ("进攻", [a]):
            yield "加子", b, other, a, None
        # 合成换色输入。两种颜色同时取反，行动方也随之取反。
        swapped, actor = -torch.tensor(b.cells), -b.turn
        relative = torch.stack((swapped == actor, swapped == -actor)).float()
        assert torch.equal(relative, encode(b))


cases = list(probes())
labels = ("旋转", "镜像", "右移", "加子")
print("各组题数", [sum(row[0] == label for row in cases) for label in labels])
# endregion step2

# %% 让分布也参加考试
# 导读：总变差为零代表每个位置的概率都对齐。另记首选随棋盘一起变换的比例。
# region step3
def evaluate(net):
    hits = {key: [] for key in labels}
    aligned, distance = [], []
    for label, b, other, answer, perm in cases:
        p, q = net.predict(b)[0], net.predict(other)[0]
        hits[label].append(best(q) == answer)
        if perm:
            aligned.append(perm[best(p)] == best(q))
            distance.append(sum(abs(p[i]-q[j]) for i, j in enumerate(perm))/2)
    return [accuracy(net, exam), mean(aligned), mean(distance)] + [mean(hits[k]) for k in labels]


report, timings, show_time = [], {}, False
for name in ("全连接", "卷积", "残差", "注意力"):
    stats, elapsed = [], []
    for seed in SEEDS:
        net = initialize(seed)
        if name != "全连接":
            net = Spatial(name)
        start = perf_counter()
        fit(net, data, plan)
        elapsed.append(perf_counter() - start)
        _ = net.eval()
        stats.append(evaluate(net))
    timings[name] = elapsed
    cols = list(zip(*stats))
    print(name, sum(x.numel() for x in net.parameters()), "斜线 / 同步 / 距离", *map(span, cols[:3]))
    print("旋转 / 镜像 / 右移 / 加子", *map(span, cols[3:]))
    if show_time:
        print("训练秒数", span(elapsed))
    report.append((name, mean(cols[0])))
chart = ("同批训练 · 斜线进攻题首选正确率", report)
# endregion step3
