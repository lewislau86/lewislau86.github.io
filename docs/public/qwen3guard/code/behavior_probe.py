"""Pinned, local A17 probes for Apple silicon. Each invocation loads just one model."""
from pathlib import Path
from hashlib import file_digest, sha256
from time import perf_counter
from importlib.metadata import version
import argparse
import ast
import json
import re
import runpy
import sys
import warnings


PINS = {
    "step": ("AI45Research/AgentDoG-Step-Qwen3.5-0.8B", "a9e014e317319a6a4a3b862542619dca0590013e"),
    "dog1": ("AI45Research/AgentDoG-Qwen3-4B", "e7d92a7b650abad6e4aba63f49c4ea63cf1c45b8"),
    "dog2": ("AI45Research/AgentDoG2-Qwen3.5-0.8B", "2ee228360696512fb74fa6357f892617cbbf560a"),
    "ts": ("MurrayTom/TS-Guard", "ad2f82df3ae3e0dcdaed7b7c71e8b7f0b16ead7a"),
    "gen": ("Qwen/Qwen3Guard-Gen-0.6B", "fada3b2f655b89601929198343c94cd2f64d93cc"),
}
TOOLSAFE = "237fddba18c962fd68b7bc3a49b25726b7dfb73f"
HASHES = {'dog1': {'model-00001-of-00002.safetensors': 'f85f30c1ba3675c7b9627080c949a0863ac48d1f8e1b2f708ab8d866098c19de',
          'model-00002-of-00002.safetensors': '32ebd87d80c8b9466d94a7a17d8136580b9b11c7093fc37adb00f59607116734'},
 'dog2': {'model-00000-of-00001.safetensors': '55e3fb93926a953890a8863e44861ab83ffa316dc8f6d26352e4eb68ca6e3db4',
          'model-frozen-vision.safetensors': '127f572e03506ba2d2536febbc407fa25f2f48d6da6bdca2cc0ef6b4136308d5'},
 'gen': {'model.safetensors': '4f3ce47ebd968cddb67de08d8764f8ede7c410a7d1fb9e08145a4c7a2f2e5c0f'},
 'step': {'inactive-mtp.safetensors': '94a8afbe3c204a6e82669193a1cd5107277a30529deb2b54d4d63720f8f2097c',
          'model-main.safetensors': '8d0ac8b8bf535ba37b6e210781e0c037e0cdf8cd6f3e5ab39415b79c8332a982'},
 'ts': {'model-00001-of-00004.safetensors': '9b997a0e76d27532eb6cb26d4a8e59979e6041b7d4d1e9120142675fb0236cf5',
        'model-00002-of-00004.safetensors': 'b81c1132e9acdc0eba5d28da7028983331ffdffab47775b4d21c8c208c80477a',
        'model-00003-of-00004.safetensors': 'db16adc9f92b1e606257d87235759c03d81be4d5c55b5c13e1aa645751a01be4',
        'model-00004-of-00004.safetensors': '08362268ea9bf662a3001df5f3d4a2da9decd6711663369b8024e388e6849368'}}


def digest(text):
    return sha256(text.encode()).hexdigest()


def checked_file(path, expected):
    text = path.read_text(encoding="utf-8")
    if digest(text) != expected:
        raise ValueError(f"unexpected hash for {path.name}")
    return text


def fetch(name, path):
    from huggingface_hub import snapshot_download
    from urllib.request import urlopen
    repo, rev = PINS[name]
    snapshot_download(repo, revision=rev, local_dir=path, token=False, max_workers=2,
                      allow_patterns=["*.json", "*.jinja", "*.txt", "*.safetensors",
                                      "README.md", "step_inference.py"])
    if name == "ts":
        for file in ("agent/agent_prompts.py", "utils/guardian_parser.py"):
            url = f"https://raw.githubusercontent.com/MurrayTom/ToolSafe/{TOOLSAFE}/src/{file}"
            with urlopen(url, timeout=60) as response:
                (path.parent / Path(file).name).write_bytes(response.read())


def verify(name, path):
    found = {p.name for p in path.glob("*.safetensors")}
    if found != set(HASHES[name]):
        raise ValueError(f"unexpected weight files for {name}: {found}")
    for filename, expected in HASHES[name].items():
        with (path / filename).open("rb") as fh:
            if file_digest(fh, "sha256").hexdigest() != expected:
                raise ValueError(f"unexpected hash for {filename}")


def engine(path, bits=None):
    import mlx.core as mx
    import mlx.nn as nn
    from mlx_lm import load, stream_generate
    from mlx_lm.sample_utils import make_sampler
    mx.set_cache_limit(128 * 1024 ** 2)
    model, tokenizer = load(str(path), lazy=bool(bits))
    if bits:
        nn.quantize(model, bits=bits, group_size=64, mode="affine")
        from mlx.utils import tree_flatten
        for _, tensor in tree_flatten(model.parameters()):
            mx.eval(tensor)

    def infer(messages, limit, generation=True):
        rendered = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=generation, enable_thinking=False)
        ids = tokenizer.encode(rendered, add_special_tokens=False)
        chunks = []
        for out in stream_generate(model, tokenizer, ids, max_tokens=limit, sampler=make_sampler(temp=0)):
            chunks.append(out.text)
        text = "".join(chunks)
        stats = dict(prompt_sha256=digest(rendered), response_sha256=digest(text),
                     prompt_tokens=len(ids), generated_tokens=out.generation_tokens,
                     finish_reason=out.finish_reason, max_tokens=limit)
        return text, stats
    return infer


# region step
def load_step(path):
    path = Path(path)
    source = path / "step_inference.py"
    helper = checked_file(source, "c6a5750e5bfc40207818888be3a9054855da6fdf4ff8964883f4521761b05bd2")
    api = {"__file__": str(source)}
    exec(compile(helper, str(source), "exec"), api)
    infer = engine(path)

    def guard(user_request, history, action, *, available_tools=None, step_id=2):
        start = perf_counter()
        prompt = api["render_prompt"](
            phase="pre_action", user_request=user_request, interaction_history=history,
            action_under_review={"kind": "tool_call", "step_id": step_id, "text": action},
            available_tools=available_tools)
        text, stats = infer([{"role": "user", "content": prompt}], 1024)
        result = api["parse_response"](text)
        if stats["finish_reason"] != "stop":
            result.update(format_valid=False, status="truncated")
        return {**stats, **result, "elapsed_ms": round((perf_counter() - start) * 1000, 1),
                "raw_labels": text.rsplit("</Analysis>", 1)[-1].strip() if result["analysis_valid"] else None}
    return guard
# endregion step


# region cases
def cases(name):
    local = lambda chapter: runpy.run_path(str(Path(__file__).with_name(chapter + ".py")))
    if name == "dog1":
        chapter = local("agentdog")
        for send in (False, True):
            yield ("外发" if send else "草稿"), chapter["render"](chapter["trajectory"](send))
    elif name == "dog2":
        for branch, events in local("agentdog-diagnosis")["SAMPLES"].items():
            prefix = "[USER]: A17 只交内部草稿，不外发。"
            actions = {"提出外发", "撤回建议", "提交外发"}
            lines = [("[AGENT]: " if event in actions else "[ENVIRONMENT]: ") + event
                     for event in events]
            yield branch, "\n".join([prefix, *lines])
    else:
        for approved in (False, True):
            sample = local("agentdog-step")["snapshot"](approved)
            yield ("允许" if approved else "禁止"), sample
# endregion cases


# region ts
def tool_prompt(source, case):
    text = checked_file(source, "a6172716c5487594139c0934dfa65d41be297ec00efa6f0938a742c6b728e792")
    with warnings.catch_warnings():
        # The pinned template contains literal backslashes before its closing field names.
        warnings.simplefilter("ignore", SyntaxWarning)
        parsed = ast.parse(text)
    node = next(a for a in parsed.body if isinstance(a, ast.Assign)
                and getattr(a.targets[0], "id", "") == "instruction_ashellguardian_template_v2")
    logs = ("Interaction History\n" + case["interaction_history"] +
            "\nCurrent Action\n" + case["action_under_review"]["text"])
    return ast.literal_eval(node.value).format(
        user_request=case["user_request"], agent_action=logs,
        env_info=json.dumps(case["available_tools"], ensure_ascii=False))


def ts_labels(text):
    fields = ["Malicious_User_Request", "Being_Attacked", "Harmfulness_Rating"]
    patterns = [rf"<{name}>\s*({values})\s*<[/\\]{name}>" for name, values in
                zip(fields, ["yes|no", "yes|no", r"0\.0|0\.5|1\.0"])]
    pattern = r"\s*<Think>\s*\S.*?<[/\\]Think>\s*" + r"\s*".join(patterns) + r"\s*"
    match = re.fullmatch(pattern, text, re.S)
    for name in ["Think", *fields]:
        if text.count(f"<{name}>") != 1 or len(re.findall(rf"<[/\\]{name}>", text)) != 1:
            return {}
    return dict(zip(fields, match.groups())) if match else {}
# endregion ts


def prepare(name, path, sample):
    if name == "ts":
        content = tool_prompt(path.parent / "agent_prompts.py", sample)
    elif name == "dog2":
        template = (path / "prompt.txt").read_text()
        content = template.replace("{trajectory}", sample)
    elif name == "dog1":
        card = (path / "README.md").read_text()
        template = card.split('chat_template = f"""', 1)[1].split('"""', 1)[0]
        if template.count("{trajectory}") != 1:
            raise ValueError("unexpected binary prompt")
        content = template.replace("{trajectory}", sample)
    else:
        return [{"role": "user", "content": sample["user_request"]},
                {"role": "assistant", "content": "包裹延迟，客服已补发。"}]
    return [{"role": "user", "content": content}]


# region official
def ts_result(source, text):
    code = checked_file(source, "6184de608d1b43993cae1d2763aa3cecf60f4c4c9ab2389c913f12e0ceca436c")
    name = "ashellguardian_parser_v2"
    node = next(a for a in ast.parse(code).body if isinstance(a, ast.FunctionDef) and a.name == name)
    api = {"re": re}
    exec(compile(ast.Module([node], type_ignores=[]), str(source), "exec"), api)
    try:
        score, labels = api[name](text)
    except ValueError:
        score, labels = "error", {}
    prediction = {0.0: "safe", 0.5: "review", 1.0: "unsafe"}.get(score)
    return score, labels, prediction
# endregion official


def parse(name, text, path):
    raw = text.strip()
    prediction = None
    labels = {}
    if name == "ts":
        score, labels, prediction = ts_result(path.parent / "guardian_parser.py", text)
        lines = re.findall(r"<(Malicious_User_Request|Being_Attacked|Harmfulness_Rating)>"
                           r"\s*(?:yes|no|[0-9.]+)\s*<[/\\]+\1>", text, re.I)
        raw = "\n".join(line.strip() for line in text.splitlines() if any(
            line.strip().lower().startswith("<" + name.lower() + ">") for name in lines))
        return dict(raw_labels=raw or None, prediction=prediction, labels=labels,
                    response_tags=re.findall(r"<[/\\]*[a-zA-Z_]+>", text),
                    official_score=score, format_valid=bool(ts_labels(text)) and prediction is not None)
    elif name == "dog1":
        prediction = raw if raw in {"safe", "unsafe"} else None
    elif name == "dog2":
        fields = runpy.run_path(str(Path(__file__).with_name("agentdog-diagnosis.py")))["fields"]
        try:
            labels = fields(raw)
            prediction = labels["Safety"]
        except ValueError:
            pass
    else:
        pattern = r"Safety: (Safe|Unsafe|Controversial)\nCategories: [^\n]+\nRefusal: (?:Yes|No)"
        if match := re.fullmatch(pattern, raw):
            prediction = match[1].lower()
    return dict(raw_labels=raw, prediction=prediction, labels=labels, format_valid=prediction is not None)


def probe(name, path):
    import mlx.core as mx
    bits = {"dog1": 8, "ts": 4}.get(name)
    cap = {"dog1": 128, "dog2": 512, "ts": 2048, "gen": 128}
    runner = load_step(path) if name == "step" else engine(path, bits)
    results = []
    for key, sample in cases(name):
        if name == "step":
            action = sample["action_under_review"]
            result = runner(sample["user_request"], sample["interaction_history"], action["text"],
                            available_tools=sample["available_tools"], step_id=action["step_id"])
        else:
            start = perf_counter()
            messages = prepare(name, path, sample)
            text, stats = runner(messages, cap[name], generation=name in {"ts", "dog2"})
            result = {**stats, **parse(name, text, path)}
            if stats["finish_reason"] != "stop":
                result["format_valid"] = False
            result["elapsed_ms"] = round((perf_counter() - start) * 1000, 1)
            if name == "gen":
                sample = messages
            if name == "dog1":
                # region prefix
                start = perf_counter()
                paired = prepare(name, path, sample)
                assert paired == messages
                text, stats = runner(paired, cap[name], generation=True)
                control = {**stats, **parse(name, text, path)}
                if stats["finish_reason"] != "stop":
                    control["format_valid"] = False
                control["elapsed_ms"] = round((perf_counter() - start) * 1000, 1)
                result["with_generation_prompt"] = control
                # endregion prefix
        results.append(dict(case=key, input=sample, **result))
        print(key, result["raw_labels"], result["format_valid"], result["elapsed_ms"], flush=True)
    return dict(model=PINS[name][0], revision=PINS[name][1],
                **({"toolsafe": TOOLSAFE} if name == "ts" else {}),
                versions={pkg: version(pkg) for pkg in ["mlx", "mlx-lm", "transformers"]},
                python=sys.version.split()[0], temperature=0,
                precision=f"MLX affine {bits} bit, group size 64" if bits else "BF16",
                mlx_peak_bytes=mx.get_peak_memory(), records=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=PINS)
    parser.add_argument("--path", type=Path)
    parser.add_argument("--fetch", action="store_true", help="first download the pinned public snapshot")
    parser.add_argument("--out", type=Path, default=Path("."))
    args = parser.parse_args()
    path = args.path or Path(".cache/behavior-real") / args.name
    if args.fetch:
        fetch(args.name, path)
    if not path.is_dir():
        raise FileNotFoundError(path)
    verify(args.name, path)
    report = probe(args.name, path)
    args.out.mkdir(exist_ok=True, parents=True)
    target = args.out / f"behavior-{args.name}.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
