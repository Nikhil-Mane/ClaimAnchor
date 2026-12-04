import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from claimanchor.cli import MAX_FILE_BYTES, main

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = main(list(args))
        except SystemExit as exit_:
            code = exit_.code
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_files_produce_json(self):
        code, out, _ = run("--reference", str(SAMPLES / "policy.txt"),
                           "--answer", str(SAMPLES / "answer.txt"))
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)["claims"]), 3)

    def test_demo(self):
        code, out, _ = run("--demo")
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)["examples"]), 4)

    def test_usage_errors_exit_2(self):
        cases = [
            (),
            ("--demo", "--answer-text", "x"),
            ("--serve", "--answer-text", "x"),
            ("--serve", "--demo"),
            ("--serve", "--port", "70000"),
            ("--reference-text", "A policy.", "--answer-text", ""),
            ("--reference-text", "", "--answer-text", "A claim."),
            ("--reference", "missing.txt", "--answer-text", "A claim."),
        ]
        for args in cases:
            with self.subTest(args=args):
                self.assertEqual(run(*args)[0], 2)

    def test_bad_files_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, data in (("big.txt", b"a" * (MAX_FILE_BYTES + 1)),
                               ("binary.txt", b"\xff\xfe\x00")):
                path = Path(folder) / name
                path.write_bytes(data)
                with self.subTest(name):
                    code, _, err = run("--reference", str(path), "--answer-text", "x")
                    self.assertEqual(code, 2)
                    self.assertIn("could not read input", err)


if __name__ == "__main__":
    unittest.main()
