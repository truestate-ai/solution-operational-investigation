import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import run

class SolutionTests(unittest.TestCase):
    def test_docker_build_context_excludes_private_outputs(self):
        import io, runpy, shutil, sys, tarfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "package"
            target.mkdir()
            source = Path(__file__).resolve().parent
            manifest = json.loads((source / "manifest.json").read_text())
            names = ["manifest.json", *manifest["files"]]
            for name in names:
                shutil.copyfile(source / name, target / name)
            (target / "private.csv").write_text("Private fixture; excluded from image context")
            (target / "output").mkdir()
            (target / "output" / "report.md").write_text("Private generated result")
            calls = []
            def capture(command, **kwargs):
                calls.append((command, kwargs))
            with patch.object(sys, "argv", ["deploy.py", "--execute"]), patch("subprocess.run", side_effect=capture):
                runpy.run_path(str(target / "deploy.py"), run_name="__main__")
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0][0][:2], ["docker", "build"])
            with tarfile.open(fileobj=io.BytesIO(calls[0][1]["input"])) as archive:
                self.assertEqual(set(archive.getnames()), set(names))
                self.assertNotIn("private.csv", archive.getnames())
                self.assertNotIn("output/report.md", archive.getnames())

    def test_input_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_file = Path(tmp) / "report.md"
            source = Path(__file__).with_name("sample.csv").read_bytes()
            input_file.write_bytes(source)
            with self.assertRaisesRegex(ValueError, "overwrite"):
                run.execute(input_file, Path(tmp))
            self.assertEqual(input_file.read_bytes(), source)

    def test_user_input_origin_and_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_file = Path(tmp) / "customer.csv"
            source = Path(__file__).with_name("sample.csv").read_bytes()
            input_file.write_bytes(source)
            run.execute(input_file, Path(tmp) / "results")
            receipt = json.loads((Path(tmp) / "results/provenance.json").read_text())
            self.assertEqual(receipt["data_origin"], "user_supplied_not_verified")
            self.assertEqual(receipt["input"]["sha256"], hashlib.sha256(source).hexdigest())

    def test_sample_and_hash_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            result = run.execute(Path(__file__).with_name("sample.csv"), output)
            self.assertTrue(result["metrics"])
            receipt = json.loads((output / "provenance.json").read_text())
            self.assertEqual(receipt["solution_id"], run.SOLUTION_ID)
            self.assertEqual(receipt["data_origin"], "bundled_synthetic")
            for name, digest in receipt["outputs"].items():
                self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), digest)
            self.assertTrue(receipt["source_files"]["run.py"])

    def test_changes_reconcile(self):
        result=run.analyze([{"period":"prior","segment":"a","revenue":"100","units":"10"},{"period":"current","segment":"a","revenue":"70","units":"8"},{"period":"prior","segment":"b","revenue":"50","units":"5"},{"period":"current","segment":"b","revenue":"60","units":"6"}])
        self.assertEqual(result["metrics"]["revenue_change"], -20)
        self.assertAlmostEqual(result["metrics"]["segment_reconciliation_error"], 0)
        self.assertEqual(result["segments"][0]["segment"], "a")

    def test_missing_comparison_period_is_rejected(self):
        with self.assertRaises(ValueError):
            run.analyze([{"period":"current","segment":"a","revenue":"10","units":"1"}])

if __name__ == "__main__":
    unittest.main()
