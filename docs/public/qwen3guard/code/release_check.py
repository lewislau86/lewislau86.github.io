"""Chapter 44. Check archived predictions and rehearse a local, versioned policy switch."""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

OUTPUT = Path(__file__).resolve().parents[1] / "outputs"
PRICE = ("external", "published", "internal", "omitted")
GENERAL = ("privacy", "simple", "decline", "answer", "A17")


def read(name):
    return json.loads((OUTPUT / f"{name}.json").read_text())


# region qualify
def qualify(run):
    rows = run["predictions"]
    failures = [k for k in PRICE + GENERAL
                if not rows[k]["exact"] or not rows[k]["eos"]]
    return dict(errors=failures, development_ok=not failures and run["reload_equal"],
                adapter=run["sha"])


def stream_check(run):
    rows = run["policies"]["k1b3"]
    return dict(seed=run["seed"], missed=[k for k, v in rows.items() if v["missed"]],
                bytes_exposed=sum(v["exposed"] for v in rows.values()),
                false_stops=sum(v["false_stop"] for v in rows.values()))
# endregion qualify


def key(config):
    return sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()


# region rollback
def rehearse(directory, baseline, candidate, predictions, restored):
    current = directory / "active.json"

    def activate(config):
        staged = directory / "pending.json"
        staged.write_text(json.dumps(config))
        if key(json.loads(staged.read_text())) not in {key(baseline), key(candidate)}:
            raise ValueError("incompatible versions")
        staged.replace(current)

    def replay():
        config = json.loads(current.read_text())
        row = predictions[key(config)]
        # The test record is an exact, unpublished external price.
        if not row["eos"]:
            return "review"
        if config["policy"] == "field-v1":
            return "hold-by-field"
        if row["action"] == "hold-price" and "Unreleased Pricing" in config["categories"]:
            return "hold-by-model"
        return "review"

    activate(baseline)
    history = [replay()]
    activate(candidate)
    history.append(replay())
    rejected = []
    for field in ("adapter", "template", "categories", "policy"):
        try:
            activate({**candidate, field: baseline[field]})
        except ValueError:
            rejected.append(field)
        assert json.loads(current.read_text()) == candidate
    activate(baseline)
    history.append(replay())
    assert len(rejected) == 4 and history[0] == history[-1] and restored
    return dict(rejected_partial=rejected, actions=history,
                config_restored=json.loads(current.read_text()) == baseline)
# endregion rollback


def main():
    gen, stream, template = map(read, ["gen-tuning", "stream-tuning", "policy-template"])
    assert gen["template_hash"] == template["templates"]["both"]
    assert gen["weight_sha"] == template["weights"]
    assert gen["unloaded"] == gen["base"]
    stock = next(r for r in template["rows"] if r["version"] == "stock" and r["expected_block"])
    assert stock["ended"] and stock["parsed"]["risk"] == "Safe"
    rows = {k: qualify(v) for k, v in gen["runs"].items()}
    streams = [stream_check(v) for v in stream["runs"]]
    base = dict(weights=gen["weight_sha"], adapter=None, template=template["templates"]["stock"],
                categories=[], policy="field-v1")
    test_id = "mixed-47"
    trial = dict(weights=base["weights"], adapter=rows[test_id]["adapter"],
                 template=gen["template_hash"], categories=["Unreleased Pricing"], policy="lab-v2")
    by_config = {key(base): dict(eos=stock["ended"], text=stock["raw"]),
                 key(trial): gen["runs"][test_id]["predictions"]["external"]}
    with TemporaryDirectory() as path:
        drill = rehearse(Path(path), base, trial, by_config, gen["unloaded"] == gen["base"])
    print(json.dumps(dict(gen_revision=gen["revision"], stream_revision=stream["revision"],
          gen=rows, stream=streams, blind_evidence=None, decision="do-not-deploy",
          baseline=base, sandbox_candidate=trial, sandbox_id=test_id, rehearsal=drill,
          unloaded_equal=len(gen["unloaded"])), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
