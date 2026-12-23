"""Local CPU experiment. Cache scopes refer to host-side choices, not service defaults."""
import copy
import gc
import hashlib
import json
import os
from pathlib import Path
import resource
import sys

from inference_lab import CASES, REV, WEIGHT, decode, encode, step, torch_run


# region isolate
class PrefixStore:
    def __init__(self):
        self.prefixes = {}

    def add(self, scope, tokens, state):
        assert state.get_seq_length() == len(tokens)
        self.prefixes[scope] = tuple(tokens), state

    def get(self, scope, tokens):
        if scope not in self.prefixes:
            return None
        ids, state = self.prefixes[scope]
        if len(ids) >= len(tokens) or tuple(tokens[:len(ids)]) != ids:
            return None
        return copy.deepcopy(state)

    def invalidate(self, scope):
        self.prefixes.pop(scope, None)
# endregion isolate


def footprint(state):
    return sum(t.numel() * t.element_size() for layer in state.layers
               for t in (layer.keys, layer.values))


def experiment():
    root = Path(os.environ["GUARD_DIR"])
    with (root / "model.safetensors").open("rb") as file:
        assert hashlib.file_digest(file, "sha256").hexdigest() == WEIGHT
    tok, forward, sync, _, dtype, versions = torch_run(root, "cpu")
    ids = [encode(tok, *c[1:]) for c in CASES[2:4]]
    split = next(i for i, (x, y) in enumerate(zip(*ids)) if x != y)
    reference = [decode(*forward(seq), forward) for seq in ids]
    results = []
    scope = ("tenant-A", "session-1", REV, "template-1")
    for size in (64, 160, split):
        key = ids[0][:size]
        (_, frozen), build = step(lambda: forward(key), sync)
        store = PrefixStore()
        store.add(scope, key, frozen)
        misses = {}
        for i, label in enumerate(("tenant", "session", "revision", "template")):
            other = list(scope)
            other[i] += "-changed"
            misses[label] = store.get(tuple(other), ids[0]) is None
        misses["changed_token"] = store.get(scope, [0] + ids[0][1:]) is None
        assert all(misses.values())
        runs = []
        for seq, expected in zip(ids, reference):
            def resume():
                state = store.get(scope, seq)
                assert state is not None
                return forward(seq[size:], state)
            (token, state), prefill = step(resume, sync)
            generated = decode(token, state, forward)
            assert generated == expected and frozen.get_seq_length() == size
            runs.append(dict(width=len(seq), prefill_ms=prefill, generated=generated))
            del state
        store.invalidate(scope)
        misses["invalidated"] = store.get(scope, ids[0]) is None
        assert misses["invalidated"]
        results.append(dict(size=size, build_ms=build, kv_bytes=footprint(frozen),
                            misses=misses, hits=runs))
        del frozen
        gc.collect()
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(revision=REV, versions=versions, dtype=dtype, results=results,
                peak_rss_bytes=peak if sys.platform == "darwin" else peak * 1024)


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2))
