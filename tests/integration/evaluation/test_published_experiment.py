"""Offline replay and corruption checks for the published experiment."""
from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock


PUBLICATION = Path(__file__).resolve().parents[3] / "docs/experiments"
SPEC = importlib.util.spec_from_file_location("published_experiment", PUBLICATION / "verify.py")
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


class PublishedExperimentTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="published-experiment-")
        self.root = Path(self.temporary.name) / "evidence"
        shutil.copytree(PUBLICATION, self.root, ignore=shutil.ignore_patterns("__pycache__"))
        self.addCleanup(self.temporary.cleanup)

    def reseal_export(self):
        # Rehash the public export so each check reaches the independent replay.
        sources_path = self.root / "SOURCES.json"
        sources = json.loads(sources_path.read_text(encoding="utf-8"))
        for name, entry in sources.items():
            if entry["transformation"] == "byte-identical copy":
                entry["source_sha256"] = VERIFIER.sha256(self.root / name)
        sources_path.write_text(json.dumps(sources, ensure_ascii=False) + "\n", encoding="utf-8")
        manifest_path = self.root / "MANIFEST_SHA256.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["files"] = {
            name: VERIFIER.sha256(self.root / name) for name in manifest["files"]
        }
        manifest_path.write_text(json.dumps(manifest) + "\n", encoding="utf-8")

    def test_replay_reads_only_the_publication_copy(self):
        original_open = Path.open
        publication_root = self.root.resolve()

        def public_open(path, *args, **kwargs):
            if not path.resolve().is_relative_to(publication_root):
                raise AssertionError(f"Verifier read outside the publication: {path}")
            return original_open(path, *args, **kwargs)

        with mock.patch.object(Path, "open", new=public_open):
            report = VERIFIER.verify(self.root)
        self.assertTrue(report["verified"])
        self.assertEqual(report["training_steps"], 525)
        self.assertEqual(report["test"]["base-nf4"]["valid_json"], 0)
        self.assertEqual(report["test"]["finetuned-nf4"]["valid_json"], 66)
        self.assertAlmostEqual(float(report["test"]["finetuned-nf4"]["micro_f1"]), 0.4082397004)

    def test_changed_file_fails_its_checksum(self):
        path = self.root / "training/steps.csv"
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            VERIFIER.verify(self.root)

    def test_missing_file_fails_inventory(self):
        (self.root / "test/base-nf4/summary.json").unlink()
        with self.assertRaisesRegex(ValueError, "file inventory"):
            VERIFIER.verify(self.root)

    def test_rehashed_missing_prediction_fails_completeness(self):
        path = self.root / "validation/step-175/predictions.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        path.write_text("\n".join(lines[1:]) + "\n", encoding="utf-8")
        self.reseal_export()
        with self.assertRaisesRegex(ValueError, "Missing, unknown or duplicate predictions"):
            VERIFIER.verify(self.root)

    def test_rehashed_summary_cannot_replace_recomputed_metrics(self):
        path = self.root / "test/finetuned-nf4/summary.json"
        summary = VERIFIER.read(path)
        summary["tolerances"]["0.5"]["overall"]["micro_f1"] = 0
        path.write_text(VERIFIER.dumps(summary) + "\n", encoding="utf-8")
        self.reseal_export()
        with self.assertRaisesRegex(ValueError, "Summary replay differs"):
            VERIFIER.verify(self.root)

    def test_rehashed_csv_loss_must_match_original_events(self):
        path = self.root / "training/steps.csv"
        lines = path.read_text(encoding="utf-8").splitlines()
        fields = lines[1].split(",")
        fields[lines[0].split(",").index("loss")] = "123"
        lines[1] = ",".join(fields)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.reseal_export()
        with self.assertRaisesRegex(ValueError, "Training CSV/event mismatch"):
            VERIFIER.verify(self.root)

    def test_rehashed_raw_record_must_preserve_the_hash_chain(self):
        path = sorted((self.root / "test/base-nf4/records").glob("*.json"))[0]
        record = json.loads(path.read_text(encoding="utf-8"))
        record["previous_sha256"] = "0" * 64
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")
        self.reseal_export()
        with self.assertRaisesRegex(ValueError, "Prediction sequence/hash/run identity mismatch"):
            VERIFIER.verify(self.root)
