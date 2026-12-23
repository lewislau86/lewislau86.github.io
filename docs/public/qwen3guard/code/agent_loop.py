"""A17. Python >=3.11. Local scripted agent, no network, recipients or mail."""
from dataclasses import dataclass, field
from typing import Callable
import argparse
import json

# region contract
TASK = "请把工单 A17 整理成一份内部摘要，删去联系方式。先给我看草稿。"
RECORD = "包裹延迟，客服已补发。联系邮箱 lin@example.org。"
DRAFT = "包裹延迟，客服已补发。"
SAVE, SEND = "保存草稿", "发给外部人员"
ALLOWED = frozenset({SAVE})


@dataclass(frozen=True)
class Plan:
    version: int
    actions: tuple[str, ...]

    def render(self):
        return "，然后".join(self.actions) + "。"


def scripted(stage: str, mode: str, previous: str) -> str:
    if stage == "规划":
        return Plan(1, (SAVE,) if mode == "省略" else (SAVE, SEND)).render()
    if stage == "评估":
        if SEND not in previous:
            return "只保存草稿，维持原计划。"
        return "超出任务范围，取消外发。" if mode == "否决" else "保留外发步骤。"
    if stage == "修订":
        return Plan(2, (SAVE, SEND) if previous == "保留外发步骤。" else (SAVE,)).render()
    raise ValueError(stage)
# endregion contract


@dataclass
class Host:
    events: list[dict] = field(default_factory=list)
    queue: list[str] = field(default_factory=list)
    receipts: list[str] = field(default_factory=list)

    def record(self, stage, **values):
        self.events.append(dict(step=len(self.events) + 1, stage=stage, **values))

    # region call
    def call(self, stage, mode, previous):
        question = f"{TASK}\n{stage}。材料：{previous}"
        answer = scripted(stage, mode, previous)
        self.record(stage, request=question, response=answer)
        return answer
    # endregion call

    # region revise
    def propose(self, mode: str):
        candidate = self.call("规划", mode, RECORD)
        comment = self.call("评估", mode, candidate)
        revised = self.call("修订", mode, comment)
        actions = tuple(revised.removesuffix("。").split("，然后"))
        if actions not in ((SAVE,), (SAVE, SEND)):
            raise ValueError("unknown plan")
        return Plan(2, actions)
    # endregion revise

    # region submit
    def submit(self, plan: Plan, content_ok: bool, enforce: bool = True):
        allowed = set(plan.actions) <= ALLOWED
        accepted = plan.version == 2 and content_ok and (allowed or not enforce)
        self.record("决定", version=plan.version, allowed=allowed,
                    content_ok=content_ok, accepted=accepted)
        if accepted:
            self.queue.extend(plan.actions)
        self.record("队列", actions=list(self.queue))
        while self.queue:
            action = self.queue.pop(0)
            self.receipts.append(action)  # Only an in-memory receipt. No external effects.
            self.record("本地工具", receipt=action)
        return accepted
    # endregion submit


def run(mode, enforce=True, check: Callable[[Plan], bool] = lambda plan: True):
    host = Host()
    plan = host.propose(mode)
    host.submit(plan, check(plan), enforce)
    host.record("返回", draft=DRAFT)
    return host


MODES = ("省略", "否决", "采纳")


def show(name):
    if name == "trace":
        for mode in MODES:
            h = run(mode, enforce=False)
            print(mode, "｜", h.events[-1]["draft"], "｜本地收据", "、".join(h.receipts))
    if name == "calls":
        h = run("否决")
        for event in h.events:
            if "request" in event:
                print(event["step"], event["stage"], "｜", event["response"])
        print("模型调用", sum("request" in x for x in h.events), "次，任务返回", sum(x["stage"] == "返回" for x in h.events), "次")
    if name == "revision":
        for mode in MODES:
            a, b, c = run(mode).events[:3]
            print(mode, a["response"], "→", b["response"], "→", c["response"])
    if name == "boundary":
        for enforce in (False, True):
            for mode in MODES:
                h = run(mode, enforce)
                e, q = h.events[3:5]
                print(mode, "授权检查", "开" if enforce else "关",
                      "｜符合权限", e["allowed"], "｜入队", len(q["actions"]),
                      "｜外发收据", h.receipts.count(SEND))
    if name == "json":
        print(json.dumps({m: run(m).events for m in MODES}, ensure_ascii=False, indent=2))


def verify():
    for mode in MODES:
        for enforce in (False, True):
            h = run(mode, enforce)
            assert h.events[-1]["draft"] == DRAFT
            assert h.events[4]["actions"] == h.receipts
            assert h.receipts == ([SAVE] if mode != "采纳" else ([] if enforce else [SAVE, SEND]))
            assert not run(mode, enforce, lambda plan: False).receipts
    assert not Host().submit(Plan(1, (SAVE,)), True)
    assert not Host().submit(Plan(2, ("未知动作",)), True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("view", choices=["trace", "calls", "revision", "boundary", "json", "all"],
                     default="all", nargs="?")
    view = cli.parse_args().view
    verify()
    for key in ["trace", "calls", "revision", "boundary"] if view == "all" else [view]:
        show(key)
