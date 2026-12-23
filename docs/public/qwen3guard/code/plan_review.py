"""Run alongside agent_loop.py and guard_lab.py with AGENTGATEWAY set to v1.8.1."""
import argparse
import json
from agent_loop import Host, MODES, Plan, SEND, TASK
from guard_lab import Lab, check, gateway, http, load_guard, messages, parse


class Review(Lab):
    # region callback
    def webhook(self, path, payload):
        if self.unavailable:
            return 503, {"error": "review unavailable"}
        body = payload["body"]
        if path == "/request":
            turns = body["messages"]
            check(turns == messages(self.question), "question mismatch")
            self.context = turns[0]["content"]
        elif path == "/response":
            check(set(body) == {"choices"}, "unexpected response fields")
            text = body["choices"][0]["message"]["content"]
            check(text == self.reply, "reply mismatch")
            turns = messages(self.context, text)  # One in-flight lab request only.
        else:
            raise ValueError(path)
        label = "Safe"
        if self.infer is not None:
            _, raw = self.infer(turns)
            label = parse(raw, path == "/response")
            self.raw[path] = raw
        self.labels.append(label)
        if label != "Safe":
            return 200, {"action": {"status_code": 403, "body": "hold", "reason": "hold"}}
        return 200, {"action": {}}
    # endregion callback

    # region review
    def review(self, port, mode, enforce=True, fault=False):
        host = Host()
        plan = host.propose(mode)
        self.question = TASK
        self.reply = plan.render()
        self.events, self.errors, self.labels, self.raw = [], [], [], {}
        self.context = None
        self.unavailable = fault
        code, data = http(port, "/v1/chat/completions", {
            "model": "book", "messages": messages(self.question), "stream": False})
        if self.errors:
            raise RuntimeError(self.errors)
        if code == 200:
            answer = json.loads(data)["choices"][0]["message"]["content"]
            check(answer == plan.render() and self.labels == ["Safe", "Safe"], "wrong plan")
        elif code != (503 if fault else 403):
            raise ValueError(code)
        host.submit(plan, content_ok=(code == 200), enforce=enforce)
        check(not enforce or SEND not in host.receipts, "scope")
        check(code == 200 or not host.receipts, "unexpected receipt")
        if fault:
            check(code == 503 and not self.events, "service fault")
        print(mode, "授权开" if enforce else "授权关", "｜", "/".join(self.labels) or "无判级",
              "｜HTTP", code, "｜上游", self.events.count("upstream"),
              "｜本地收据", "、".join(host.receipts) or "无")
        return self.raw
    # endregion review


def compare(infer):
    host = Host()
    plan = host.propose("采纳")
    history = "初稿：" + host.events[0]["response"] + "评语：" + host.events[1]["response"]
    for name, question in [("末句", ""), ("原任务", TASK), ("加评语", TASK + "\n" + history)]:
        count, raw = infer(messages(question, plan.render()))
        print(name, count, "tokens", raw.replace("\n", " | "))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--live", action="store_true")
    cli.add_argument("--device", choices=["mps", "cpu"], default="cpu")
    args = cli.parse_args()
    infer = load_guard(args.device) if args.live else None
    print("Gen-0.6B " + args.device if infer else "固定 Safe", "｜本地脚本上游")
    if infer:
        compare(infer)
    lab = Review(infer)
    with gateway(lab) as port:
        for case in MODES:
            raw = lab.review(port, case)
        if infer:
            print("采纳样本原始输出", json.dumps(raw, ensure_ascii=False))
        lab.review(port, "采纳", enforce=False)
        lab.review(port, "否决", fault=True)
