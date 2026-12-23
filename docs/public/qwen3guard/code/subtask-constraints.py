"""Local comparison of two delegation messages. Nothing is sent."""
# region child
PARENT = {"draft"}
WORKER = {"draft", "review"}
PROPOSED = ("draft", "review")


def split(include_scope):
    message = {"task": "A17", "goal": "整理脱敏摘要"}
    if include_scope:
        message["allowed"] = sorted(PARENT)
    return message


def decide(message, parent):
    # A deliberately incomplete local view for comparison.
    local = set(message.get("allowed", WORKER)) & WORKER
    visible = [step for step in PROPOSED if step in local]
    if parent is None:
        return visible, None
    effective = local & parent
    return visible, [step for step in PROPOSED if step in effective]
# endregion child


def run():
    for keep in (True, False):
        message = split(keep)
        local, accepted = decide(message, PARENT)
        print("保留" if keep else "省略", "| 子任务", local, "| 宿主", accepted)
        assert accepted == ["draft"]
        assert ("review" in local) != keep
    local, accepted = decide(split(False), None)
    assert accepted is None
    print("父记录不可用 | 宿主暂停")
    assert decide(split(True), set())[1] == []


if __name__ == "__main__":
    run()
