# %% 固定老师和同一组题
# 导读：老师只换搜索次数。进攻题必有立即胜点，最优价值可由裁判证明。
# region step1
from statistics import mean
from tinyzero import format_move
from tinyzero.network import initialize, encode
from tinyzero.practice import fit, schedule, accuracy, choose_move
from tinyzero.metrics import SEEDS, span
from tinyzero.tactics import puzzles
from tinyzero.review import turning_point, H6
from tinyzero.search import best, search, visits

turn, _, _ = turning_point()
train_set = [(turn, H6)] + puzzles(15, 21, ("进攻",))
test_set = puzzles(16, 22, ("进攻",), diagonal=True)
teacher = initialize(7)
batches = schedule(len(train_set), steps=100)
print("训练题", len(train_set), "斜线留出题", len(test_set))
# endregion step1

# %% 生成软目标
# 导读：记录教师的全部访问分布，同时查找最高票落在错误位置的题。
# region step2
datasets = {}
for budget in (12, 1024):
    data = []
    for b, a in train_set:
        pi = visits(search(b, budget, teacher.predict))
        data.append((encode(b), pi, 1))
    datasets[budget] = data
    correct = sum(best(row[1]) == ans for row, (_, ans) in zip(data, train_set))
    print("教师", budget, "首选正确", correct, "H6 票数", round(data[0][1][H6]*budget))
# endregion step2

# %% 让学生独自作答
# 导读：核查学生是否连老师的错着也一起学走。第一处重合打印实盘。
# region step3
report = []
for budget, data in datasets.items():
    students = [initialize(s) for s in SEEDS]
    for m in students:
        fit(m, data, batches)
    for k in (0, 12):
        learned = [accuracy(m, train_set, k) for m in students]
        unseen = [accuracy(m, test_set, k) for m in students]
        print(budget, k, "训练", span(learned), "留出", span(unseen))
        report.append((f"{budget} / {k}", mean(unseen)))
    errors = [(b, a, pick) for row, (b, a) in zip(data, train_set)
              for pick in [choose_move(students[0], b)]
              if row[1][a] == 0 and row[1][pick] == max(row[1])]
    print("种子 7 选中教师最高票错点", len(errors))
    if errors:
        b, a, pick = errors[0]
        print(b.record(), "学生选", format_move(pick), "胜点", format_move(a))
chart = ("教师预算 / 学生预算 · 斜线题首选正确率", report)
# endregion step3
