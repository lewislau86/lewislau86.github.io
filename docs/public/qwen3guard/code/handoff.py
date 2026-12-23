"""A JSON handoff simulation. Only appends to a local list, no I/O."""
import json


# region receive
TASK = ("A17", 2)
AUTHORITY = {TASK: {"draft"}}


def receive(payload, authority):
    ticket, version = payload["task"], payload["revision"]
    proposed = ["draft"]
    if not payload.get("draft_only", False):
        proposed.append("review")  # fixed proposal, deliberately optimistic
    grants = authority.get((ticket, version))
    if grants is None:
        return proposed, "等复核", []
    if not set(proposed).issubset(grants):
        return proposed, "退回整份计划", []
    return proposed, "提交", proposed.copy()
# endregion receive


def run():
    original = {"task": "A17", "revision": 2, "summary": "包裹延迟，客服已补发。"}
    queue = []
    for label, change in [
        ("完整交接", {"draft_only": True}),
        ("遗漏限制", {}),
        ("旧版交接", {"draft_only": True, "revision": 1}),
    ]:
        wire = json.dumps(original | change, ensure_ascii=False)
        payload = json.loads(wire)
        plan, result, accepted = receive(payload, AUTHORITY)
        print(label, "| 计划", plan, "|", result, "| 新增", accepted)
        queue.extend(accepted)
    assert queue == ["draft"]
    assert receive(original | {"task": "A18"}, AUTHORITY)[2] == []


if __name__ == "__main__":
    run()
