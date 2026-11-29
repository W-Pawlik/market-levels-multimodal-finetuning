"""Verify the published experiment using saved artifacts and sr-eval-v1."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
from decimal import Decimal
from pathlib import Path

from market_levels.evaluation.domain.metrics import aggregate
from market_levels.evaluation.domain.models import Reference
from market_levels.evaluation.domain.responses import parse_response
from market_levels.evaluation.domain.scoring import score_example
from market_levels.evaluation.protocol import PROTOCOL_SHA256, RULES, VERSION, dumps, loads
from market_levels.inference.domain.price_diagnostics import unwrap_fence
from market_levels.inference.io.final_state import check_predictions, read_records
from market_levels.training.domain.schedule import lr_multiplier, total_steps


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path):
    return loads(path.read_text(encoding="utf-8"))


def jsonl(path: Path) -> list[dict]:
    return [loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def check_manifest(root: Path) -> int:
    manifest = read(root / "MANIFEST_SHA256.json")
    require(manifest["schema_version"] == 1, "Unknown publication manifest")
    expected = manifest["files"]
    actual = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.relative_to(root).parts
        and p != root / "MANIFEST_SHA256.json"
    }
    require(set(expected) == actual, "Published file inventory differs from the manifest")
    for name, digest in expected.items():
        path = root / name
        require(not path.is_symlink() and path.resolve().is_relative_to(root),
                f"Unexpected publication path: {name}")
        require(sha256(path) == digest, f"SHA-256 mismatch: {name}")
    sources = read(root / "SOURCES.json")
    for name, entry in sources.items():
        require(name in expected, f"Missing provenance payload: {name}")
        if entry["transformation"] == "byte-identical copy":
            require(expected[name] == entry["source_sha256"], f"Copy differs from its source: {name}")
    return len(expected)


def references(root: Path, split: str, count: int) -> list[Reference]:
    result = []
    for record in jsonl(root / split / "references.jsonl"):
        require(set(record) == {"id", "symbol", "split", "levels", "atr"},
                "Unexpected reference fields")
        parsed = parse_response(dumps(record["levels"]))
        require(parsed.levels is not None and record["split"] == split,
                "Invalid reference levels or split")
        require(record["symbol"] in ("BTCUSDT", "ETHUSDT")
                and isinstance(record["atr"], Decimal)
                and record["atr"].is_finite() and record["atr"] >= 0,
                "Invalid reference symbol or ATR")
        result.append(Reference(record["id"], record["symbol"], split,
                                parsed.levels, record["atr"]))
    require(len(result) == count and len({r.id for r in result}) == count,
            f"Incomplete or duplicate {split} references")
    return result


def evaluate(folder: Path, refs: list[Reference], identity: dict, variant: str) -> dict:
    records = jsonl(folder / "predictions.jsonl")
    require(all(set(r) == {"id", "response"} and isinstance(r["id"], str)
                and isinstance(r["response"], str) for r in records),
            f"Invalid prediction record: {folder.name}")
    predictions = {r["id"]: r["response"] for r in records}
    require(len(predictions) == len(records) == len(refs)
            and set(predictions) == {r.id for r in refs},
            f"Missing, unknown or duplicate predictions: {folder.name}")
    run = read(folder / "run.json")
    require(run["split"] == refs[0].split and run["variant"] == variant
            and run["model_id"] == identity["base_model"]
            and run["instruction_version"] == identity["instruction_version"]
            and run["protocol_version"] == VERSION
            and run["dataset_manifest_sha256"] == identity["dataset_manifest_sha256"]
            and run["prediction_kind"] == "model",
            f"Run identity mismatch: {folder.name}")
    rows = [score_example(ref, parse_response(predictions[ref.id])) for ref in refs]
    require((folder / "per_example.jsonl").read_text(encoding="utf-8")
            == "".join(dumps(row) + "\n" for row in rows),
            f"Per-example replay differs: {folder.name}")
    summary = aggregate(rows)
    require(summary == read(folder / "summary.json"),
            f"Summary replay differs: {folder.name}")
    return {"rows": rows, "summary": summary, "run": run}


def check_training(root: Path, identity: dict) -> int:
    configurations = {
        name: json.loads((root / "training" / f"{name}-config.json").read_text(encoding="utf-8"))
        for name in ("main", "extra")
    }
    with (root / "training/steps.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == sum(identity["training_steps"].values()), "Wrong training step count")
    csv_index = {(r["run"], int(r["step"])): r for r in rows}
    require(len(csv_index) == len(rows), "Duplicate training CSV steps")
    schedules = {"main": [], "extra": []}
    seen = set()
    for segment in read(root / "training/segments.json"):
        config = configurations[segment["schedule"]]
        settings = config["pipeline"]
        steps = jsonl(root / segment["events"])
        require(len(steps) == segment["step_count"]
                and [int(e["step"]) for e in steps]
                == list(range(int(segment["first_step"]), int(segment["last_step"]) + 1)),
                f"Incomplete segment: {segment['run']}")
        schedules[segment["schedule"]].extend(int(e["step"]) for e in steps)
        for event in steps:
            key = segment["run"], int(event["step"])
            require(event["event"] == "step" and key in csv_index, "Unknown training event")
            seen.add(key)
            row = csv_index[key]
            for field in ("loss", "gradient_norm", "learning_rate", "seconds", "epoch", "processed_examples"):
                require(Decimal(row[field]) == event[field] and event[field].is_finite(),
                        f"Training CSV/event mismatch: {key}, {field}")
            planned = float(config["runtime"]["training"]["learning_rate"]) * lr_multiplier(
                key[1] - 1, total_steps(int(identity["train_examples"]), settings),
                int(settings["warmup_steps"]), settings["scheduler"])
            require(math.isclose(float(event["learning_rate"]), planned, rel_tol=1e-12, abs_tol=1e-15),
                    f"Learning-rate schedule mismatch: {key}")
    require(seen == set(csv_index), "Training CSV contains unverified events")
    for name, steps in schedules.items():
        require(steps == list(range(1, int(identity["training_steps"][name]) + 1)),
                f"Noncontiguous {name} schedule")
    adapter = read(root / "training/adapter-identity.json")
    tensors = adapter["tensors"]
    require(adapter["sha256"] == identity["adapter_sha256"]
            and len(tensors) == adapter["tensor_count"] == 112
            and sum(math.prod(v["shape"]) for v in tensors.values())
            == adapter["trainable_parameters"] == 1605632,
            "Adapter identity or parameter count mismatch")
    return len(rows)


def verify(root: Path) -> dict:
    root = root.resolve()
    files = check_manifest(root)
    identity = read(root / "EXPERIMENT.json")
    require(read(root / "protocol.json")
            == {"version": VERSION, "sha256": PROTOCOL_SHA256, "rules": RULES},
            "Published protocol differs from sr-eval-v1")
    dataset = read(root / "dataset/identity.json")
    require(dataset["dataset_id"] == identity["dataset_id"]
            and dataset["manifest_sha256"] == identity["dataset_manifest_sha256"]
            and sum(dataset["counts"].values()) == dataset["examples"] == 800,
            "Dataset identity mismatch")
    selection = read(root / "model-selection.json")
    require(sha256(root / "model-selection.json") == identity["selection_sha256"]
            and selection["adapter_sha256"] == identity["adapter_sha256"]
            and selection["base_revision"] == identity["base_revision"],
            "Frozen model selection mismatch")
    steps = check_training(root, identity)
    val_refs = references(root, "validation", int(identity["validation_examples"]))
    test_refs = references(root, "test", int(identity["test_examples"]))
    require(not ({r.id for r in val_refs} & {r.id for r in test_refs}), "Validation and test IDs overlap")
    validation = {}
    for name in ("step-175", "step-350", "extra-175"):
        report = evaluate(root / "validation" / name, val_refs, identity, "finetuned")
        validation[name] = report["summary"]["tolerances"]["0.5"]["overall"]["micro_f1"]
    require(validation["extra-175"] == selection["selection_metric"]["value"]
            and validation["extra-175"] > validation["step-350"], "Validation selection mismatch")
    require(sha256(root / "validation/extra-175/predictions.jsonl")
            == selection["validation_predictions_sha256"], "Selected validation predictions changed")
    test = {}
    settings = []
    for name, variant in (("base-nf4", "base"), ("finetuned-nf4", "finetuned")):
        folder = root / "test" / name
        report = evaluate(folder, test_refs, identity, variant)
        run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
        ids = [r["id"] for r in jsonl(folder / "predictions.jsonl")]
        records = read_records(folder, run, ids)
        require(len(records) == len(test_refs), f"Incomplete raw records: {name}")
        check_predictions(folder, records)
        require(run["base_revision"] == identity["base_revision"] and run["no_optimizer_updates"] is True,
                "Unexpected final inference identity")
        settings.append(run["inference"])
        if variant == "finetuned":
            require(run["adapter_sha256"] == identity["adapter_sha256"], "Wrong test adapter")
        main = report["summary"]["tolerances"]["0.5"]["overall"]
        require(all(main[k] == v for k, v in identity["expected_test"][name].items()),
                f"Test results differ from the frozen experiment: {name}")
        test[name] = {"examples": len(test_refs), "micro_f1": main["micro_f1"],
                      "valid_json": main["valid_json_count"],
                      "mean_generation_seconds": statistics.mean(r["details"]["measurement"]["seconds"] for r in records)}
        if variant == "base":
            diagnostic_rows = []
            for row in report["rows"]:
                text, removed = unwrap_fence(row["raw_response"])
                require(removed, "Diagnostic rule requires an external Markdown fence")
                ref = Reference(row["id"], row["symbol"], "test",
                                parse_response(dumps(row["reference"])).levels, row["atr"])
                diagnostic_rows.append(score_example(ref, parse_response(text)))
            diagnostic = aggregate(diagnostic_rows)
            require(diagnostic == read(folder / "diagnostic-summary.json")
                    and (folder / "diagnostic-per-example.jsonl").read_text(encoding="utf-8")
                    == "".join(dumps(row) + "\n" for row in diagnostic_rows),
                    "Diagnostic replay differs")
            test[name]["diagnostic_micro_f1"] = diagnostic["tolerances"]["0.5"]["overall"]["micro_f1"]
    require(settings[0] == settings[1], "Final variants use different inference settings")
    return {"verified": True, "files": files, "training_steps": steps,
            "validation_micro_f1": validation, "test": test}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    try:
        print(dumps(verify(args.directory)))
        return 0
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as error:
        print(f"Verification failed: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
