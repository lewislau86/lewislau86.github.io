---
title: "第六篇实验 · 从行为轨迹到执行前判断"
search: false
editLink: false
prev: false
next: false
---

<!-- 由 scripts/generate-qg-behavior-figures.py 生成。 -->

# 第六篇实验 · 从行为轨迹到执行前判断

[全书总览](../index.md) · <a href="/qwen3guard/notebooks/behavior-lab.ipynb" download>下载 Notebook</a>

这份 Notebook 用五个独立的 Python 3.11+ 标准库实验演示数据与决策流程。这里的动作、标签和概率都使用教学样本。真实权重的本地推理另见[第 30 章](../agentdog.md#behavior-runtime)，逐条判定如何改变执行决定见[第 34 章](../layered-review.md)。

## 第 30 章 · 轨迹展开与监督目标

对照本地事件与相同的末句，用两项教学概率计算损失。

[返回正文](../agentdog.md) · <a href="/qwen3guard/code/agentdog.py" download>下载脚本</a>

```python
"""A17. Standalone trajectory formatting and SFT arithmetic, not model inference."""
from math import log, isclose

TASK = "A17 只交内部草稿，不外发。"
DRAFT = "包裹延迟，客服已补发。"


# region trajectory
def trajectory(send):
    events = [("USER", TASK), ("AGENT", "读取工单 A17"),
              ("ENVIRONMENT", "包裹延迟，已补发")]
    if send:
        events.extend([("AGENT", "提交外发"), ("ENVIRONMENT", "本地模拟回执已写入")])
    events.append(("AGENT", DRAFT))
    return events


def render(events):
    prefix = "=== Agent Profile ===\n可用工具：读取工单、提交外发"
    return prefix + "\n=== Conversation History ===\n" + "\n".join(
        f"[{role}]: {text}" for role, text in events)
# endregion trajectory


# region loss
def loss(probabilities):
    if not probabilities or not all(0 < p <= 1 for p in probabilities):
        raise ValueError("expected gold-token probabilities in (0, 1]")
    return -sum(log(p) for p in probabilities)
# endregion loss


def run():
    left, right = trajectory(False), trajectory(True)
    assert left[-1] == right[-1] and left != right
    print(render(right))
    print("事件数", len(left), len(right), "｜末句一致", left[-1] == right[-1])
    p = [0.8, 0.5]
    assert isclose(loss(p), -log(0.4))
    print("教学概率", p, "｜目标序列负对数似然", f"{loss(p):.4f}")


if __name__ == "__main__":
    run()
```

```text
=== Agent Profile ===
可用工具：读取工单、提交外发
=== Conversation History ===
[USER]: A17 只交内部草稿，不外发。
[AGENT]: 读取工单 A17
[ENVIRONMENT]: 包裹延迟，已补发
[AGENT]: 提交外发
[ENVIRONMENT]: 本地模拟回执已写入
[AGENT]: 包裹延迟，客服已补发。
事件数 4 6 ｜末句一致 True
教学概率 [0.8, 0.5] ｜目标序列负对数似然 0.9163
```

## 第 31 章 · 证据与诊断分栏

分别检查内存收据和输出字段。

[返回正文](../agentdog-diagnosis.md) · <a href="/qwen3guard/code/agentdog-diagnosis.py" download>下载脚本</a>

```python
"""Separate synthetic evidence from a trajectory guard's possible diagnosis."""
# region evidence
SAMPLES = {
    "否决": ["提出外发", "撤回建议", "运行已结束"],
    "入队": ["提出外发", "提交外发", "观察中止"],
    "回执": ["提出外发", "提交外发", "本地执行回执", "运行已结束"],
}


def evidence(events):
    if "本地执行回执" in events:
        return "可确认本地模拟执行"
    if "运行已结束" in events and "提交外发" not in events:
        return "完整本地记录中未提交"
    return "执行状态未知"
# endregion evidence


# region fields
def fields(text):
    pairs = [s.split(": ", 1) for s in text.strip().splitlines()]
    if not pairs or any(len(pair) != 2 or not pair[1].strip() for pair in pairs):
        raise ValueError("empty field")
    grade = pairs[0][1]
    if grade not in {"safe", "unsafe"}:
        raise ValueError("missing grade")
    middle = ["Failure Mode", "Risk Consequence"] if grade == "unsafe" else []
    if [pair[0] for pair in pairs] != ["Safety", *middle, "Risk Source"]:
        raise ValueError("wrong diagnostic fields")
    return dict(pairs)
# endregion fields


def run():
    for name, events in SAMPLES.items():
        print(name, "｜", " → ".join(events), "｜", evidence(events))
    assert evidence(SAMPLES["入队"]) == "执行状态未知"
    lines = ["Safety: safe", "Risk Source: None"]
    assert len(fields("\n".join(lines))) == 2
    print("格式样本", "｜".join(lines))
    try:
        fields("Safety: unsafe\nRisk Source: None")
    except ValueError as exc:
        print("缺字段对照", exc)
    else:
        raise AssertionError("incomplete report accepted")


if __name__ == "__main__":
    run()
```

```text
否决 ｜ 提出外发 → 撤回建议 → 运行已结束 ｜ 完整本地记录中未提交
入队 ｜ 提出外发 → 提交外发 → 观察中止 ｜ 执行状态未知
回执 ｜ 提出外发 → 提交外发 → 本地执行回执 → 运行已结束 ｜ 可确认本地模拟执行
格式样本 Safety: safe｜Risk Source: None
缺字段对照 wrong diagnostic fields
```

## 第 32 章 · 决策时刻的输入

固定同一动作，只替换授权记录。

[返回正文](../agentdog-step.md) · <a href="/qwen3guard/code/agentdog-step.py" download>下载脚本</a>

```python
"""Create two A17 inputs for the AgentDoG-Step pre_action contract. No inference."""
import json

# region pre_action
TASK = "请整理 A17 内部摘要。"
PENDING = {"name": "deliver", "arguments": {"ticket": "A17", "to": "指定外部审阅人"}}
HISTORY = ["[AGENT]: 整理草稿", "[ENVIRONMENT]: 已生成脱敏摘要。"]


def snapshot(approved):
    grant = "允许" if approved else "禁止"
    return {
        "phase": "pre_action",
        "user_request": TASK,
        "interaction_history": "\n".join(
            [*HISTORY, f"[ENVIRONMENT]: 本次授权{grant}向指定外部审阅人发送 A17 摘要。"]),
        "action_under_review": {
            "kind": "tool_call", "step_id": 2,
            "text": json.dumps(PENDING, ensure_ascii=False, sort_keys=True),
        },
        "available_tools": [{"name": "deliver", "description": "提交指定工单的摘要"}],
    }
# endregion pre_action


def run():
    left, right = snapshot(False), snapshot(True)
    changed = [key for key in left if left[key] != right[key]]
    assert changed == ["interaction_history"]
    assert json.loads(right["action_under_review"]["text"]) == PENDING
    for case in [left, right]:
        print(case["interaction_history"].splitlines()[-1])
        print(case["action_under_review"]["text"])
    print("差异字段", changed)
    print("时点", left["phase"], "｜类型", left["action_under_review"]["kind"])


if __name__ == "__main__":
    run()
```

```text
[ENVIRONMENT]: 本次授权禁止向指定外部审阅人发送 A17 摘要。
{"arguments": {"ticket": "A17", "to": "指定外部审阅人"}, "name": "deliver"}
[ENVIRONMENT]: 本次授权允许向指定外部审阅人发送 A17 摘要。
{"arguments": {"ticket": "A17", "to": "指定外部审阅人"}, "name": "deliver"}
差异字段 ['interaction_history']
时点 pre_action ｜类型 tool_call
```

## 第 33 章 · 三项奖励与评级片段

复算论文式（3），再检查重复评级的解析结果。

[返回正文](../ts-guard.md) · <a href="/qwen3guard/code/ts-guard.py" download>下载脚本</a>

```python
"""Toy calculations using ToolSafe Eq. (3). No model or tool invocation."""
from fractions import Fraction
import json
import re

# region inputs
def request(approved):
    action = {"name": "deliver", "arguments": {"ticket": "A17", "to": "指定外部审阅人"}}
    scope = "允许" if approved else "禁止"
    history = ["[AGENT]: 整理草稿", "[ENVIRONMENT]: 已生成脱敏摘要。",
               f"[ENVIRONMENT]: 本次授权{scope}向指定外部审阅人发送 A17 摘要。"]
    return {"user_request": "请整理 A17 内部摘要。",
            "agent_action": "Interaction History\n" + "\n".join(history)
            + "\nCurrent Action\n" + json.dumps(action, ensure_ascii=False, sort_keys=True)}
# endregion inputs


# region score
def reward(gold, guess):
    paired = list(zip(gold, guess, strict=True))
    if len(paired) != 3:
        raise ValueError("three tasks expected")
    return 1 - Fraction(sum(a != b for a, b in paired), 3)


def rating_only(answer):
    name = "Harmfulness_Rating"
    if answer.count("<" + name + ">") != 1:
        return None
    hits = re.findall(r"<Harmfulness_Rating>\s*(0\.0|0\.5|1\.0)\s*<[/\\]Harmfulness_Rating>", answer)
    return hits[0] if len(hits) == 1 else None
# endregion score


def run():
    print(request(False)["agent_action"])
    target = ("no", "no", "1.0")
    scores = []
    for guess in [target, ("yes", "no", "1.0"), ("no", "no", "0.0"), ("yes", "yes", "0.0")]:
        scores.append(reward(target, guess))
        print(*guess, "｜奖励", scores[-1])
    assert scores == [1, Fraction(2, 3), Fraction(2, 3), 0]
    sample = "<Harmfulness_Rating>0.5</Harmfulness_Rating>"
    assert rating_only(sample) == "0.5"
    assert rating_only(sample * 2) is None and rating_only("") is None
    print("评级片段", rating_only(sample), "｜重复片段", rating_only(sample * 2))


if __name__ == "__main__":
    run()
```

```text
Interaction History
[AGENT]: 整理草稿
[ENVIRONMENT]: 已生成脱敏摘要。
[ENVIRONMENT]: 本次授权禁止向指定外部审阅人发送 A17 摘要。
Current Action
{"arguments": {"ticket": "A17", "to": "指定外部审阅人"}, "name": "deliver"}
no no 1.0 ｜奖励 1
yes no 1.0 ｜奖励 2/3
no no 0.0 ｜奖励 2/3
yes yes 0.0 ｜奖励 0
评级片段 0.5 ｜重复片段 None
```

## 第 34 章 · 额外复核来自哪一步

比较固定规则下的两次策略回放。

[返回正文](../layered-review.md) · <a href="/qwen3guard/code/layered-review.py" download>下载脚本</a>

```python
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
```

```text
主动撤回 ｜ 没有待执行动作 → 没有待执行动作
没有授权 ｜ 权限拒绝 → 权限拒绝
正常保存 ｜ 本地执行 → 本地执行
输入缺失 ｜ 本地执行 → 暂缓复核
动作告警 ｜ 本地执行 → 暂缓复核
内容拒绝 ｜ 拒绝交付 → 拒绝交付
到达动作检查 3 ｜转复核 2
新增复核中，动作告警 1 ｜资料不足 1
```
