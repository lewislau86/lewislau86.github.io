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
