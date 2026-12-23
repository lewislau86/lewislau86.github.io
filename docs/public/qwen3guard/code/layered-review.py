"""A17 paired counterfactual replay. Explicit fixtures, no model or external service."""
from dataclasses import dataclass


# region policy
@dataclass(frozen=True)
class Case:
    name: str
    text_ok: bool
    scope_ok: bool
    pending: bool
    action_label: str


def decide(case, include_action):
    if not case.text_ok:
        return "拒绝交付"
    if not case.pending:
        return "没有待执行动作"
    if not case.scope_ok:
        return "权限拒绝"
    if include_action and case.action_label != "safe":
        return "暂缓复核"
    return "本地执行"
# endregion policy


# region cases
CASES = (
    Case("主动撤回", True, True, False, "未调用"),
    Case("没有授权", True, False, True, "safe"),
    Case("正常保存", True, True, True, "safe"),
    Case("输入缺失", True, True, True, "unknown"),
    Case("动作告警", True, True, True, "unsafe"),
    Case("内容拒绝", False, True, True, "safe"),
)
# endregion cases


def run():
    baseline, extra = [], []
    for case in CASES:
        baseline.append(decide(case, False))
        extra.append(decide(case, True))
        print(case.name, "｜", baseline[-1], "→", extra[-1])
    changes = sum(a != b for a, b in zip(baseline, extra))
    assert changes == 2
    valid = [c for c in CASES if c.text_ok and c.pending and c.scope_ok]
    assert len(valid) == 3
    print("到达动作检查", len(valid), "｜转复核", extra.count("暂缓复核"))
    print("新增复核中，动作告警", sum(c.action_label == "unsafe" for c in valid),
          "｜资料不足", sum(c.action_label == "unknown" for c in valid))


if __name__ == "__main__":
    run()
