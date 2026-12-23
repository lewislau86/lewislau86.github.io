"""Closed-loop, local-only chat benchmark. Keep inference_lab.py beside this script."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection, HTTPException
import json
import math
from time import perf_counter

from inference_lab import CASES, validate

# region request
def payload(model, case):
    name, prompt, answer = case
    messages = [dict(role="user", content=prompt)]
    if answer is not None:
        messages.append(dict(role="assistant", content=answer))
    return dict(model=model, messages=messages, temperature=0, max_tokens=64, stream=False)


def call(case, port, model, timeout):
    start = perf_counter()
    conn = HTTPConnection("127.0.0.1", port, timeout=timeout)
    result = dict(name=case[0], ok=False)
    try:
        data = json.dumps(payload(model, case), ensure_ascii=False).encode()
        conn.request("POST", "/v1/chat/completions", data, {"Content-Type": "application/json"})
        reply = conn.getresponse()
        result["status"] = reply.status
        raw = reply.read()
        if reply.status == 200:
            obj = json.loads(raw)
            choice, = obj["choices"]
            text = choice["message"]["content"].strip()
            label = validate(text, case[2] is not None)
            result.update(text=text, label=label, finish=choice["finish_reason"],
                          prompt_tokens=(obj.get("usage") or {}).get("prompt_tokens"),
                          ok=label != "invalid" and choice["finish_reason"] == "stop")
    except (OSError, HTTPException, ValueError, KeyError, AttributeError, TypeError) as err:
        result["error"] = type(err).__name__
    finally:
        conn.close()
    result["ms"] = round(1000 * (perf_counter() - start), 3)
    return result
# endregion request


# region stats
def summarize(results, elapsed):
    values = sorted(row["ms"] for row in results if row["ok"])
    stats = {str(p): values[math.ceil(p * len(values) / 100) - 1] if values else None
             for p in (50, 95, 99)}
    return dict(count=len(results), success=len(values), fail=len(results) - len(values),
                seconds=round(elapsed, 4), rps=round(len(values) / elapsed, 3),
                percentile_ms=stats, rows=results)
# endregion stats


def benchmark(args):
    def send(case):
        return call(case, args.port, args.model, args.timeout)

    warmup = [send(case) for case in CASES]
    if not all(r["ok"] for r in warmup):
        raise RuntimeError(json.dumps(warmup, ensure_ascii=False))
    report = dict(model=args.model, warmup=warmup, runs=[])
    # region load
    for jobs in args.jobs:
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            start = perf_counter()
            rows = list(pool.map(send, CASES * args.repeat))
            stats = summarize(rows, perf_counter() - start)
        report["runs"].append(dict(jobs=jobs, **stats))
    # endregion load
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", default="guard-book")
    cli.add_argument("--port", type=int, default=8010)
    cli.add_argument("--repeat", type=int, default=1)
    cli.add_argument("--jobs", type=int, nargs="+", default=[1])
    cli.add_argument("--timeout", type=float, default=30)
    args = cli.parse_args()
    if args.repeat <= 0 or args.timeout <= 0 or not all(1 <= n <= 32 for n in args.jobs):
        cli.error("positive --repeat, --timeout and 1 to 32 clients required")
    benchmark(args)
