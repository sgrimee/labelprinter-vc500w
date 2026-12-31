import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# pycups is optional and queue_worker exits without it
with mock.patch.dict(sys.modules, {"cups": mock.MagicMock()}):
    from labelprinter import queue_worker


class TestPrintJob(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job_file = Path(tmp.name) / "label.jpg"
        self.job_file.write_bytes(b"jpeg")

    def _print_job(self, config, **run):
        """Run print_job with a mocked label-raw, return (result, run mock)."""
        config = {"host": "printer.invalid", **config}
        with mock.patch.object(queue_worker, "load_config", return_value=config):
            worker = queue_worker.QueueWorker("queue")
        with mock.patch.object(
            worker, "get_job_file", return_value=self.job_file
        ), mock.patch.object(worker, "log"), mock.patch.object(
            queue_worker.subprocess, "run", **run
        ) as run_mock:
            return worker.print_job(1, {}), run_mock

    def _failed(self, stderr):
        return subprocess.CompletedProcess([], 1, stdout="", stderr=stderr)

    def test_limit_covers_idle_wait_and_print(self):
        for config, print_timeout in (({"print_timeout": 300}, 300), ({}, 120)):
            with self.subTest(config=config):
                _, run = self._print_job(config, return_value=self._failed("x"))
                self.assertGreater(run.call_args.kwargs["timeout"], 2 * print_timeout)
                cmd = run.call_args.args[0]
                self.assertEqual(cmd[cmd.index("--timeout") + 1], str(print_timeout))

    def test_timeout_is_not_retried(self):
        (success, error, should_retry), run = self._print_job(
            {"print_timeout": 300},
            side_effect=subprocess.TimeoutExpired("label-raw", 1),
        )
        self.assertFalse(success)
        self.assertFalse(should_retry)
        self.assertIn("%ds" % run.call_args.kwargs["timeout"], error)
        self.assertIn("may have been printed", error)

    def test_busy_printer_is_retried(self):
        for stderr in (
            "ValueError: printer is BUSY",
            "TimeoutError: Printer did not become idle after 120.0 seconds",
        ):
            with self.subTest(stderr=stderr):
                result, _ = self._print_job({}, return_value=self._failed(stderr))
                self.assertEqual(result, (False, "Printer busy", True))


if __name__ == "__main__":
    unittest.main()
