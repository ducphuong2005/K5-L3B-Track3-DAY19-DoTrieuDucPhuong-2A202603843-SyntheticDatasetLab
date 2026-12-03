import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from generate_dataset import json_line, score, write_json
from schedule import load_cases


class DatasetTests(unittest.TestCase):
    def test_replay_rejects_attempt_numbers_outside_the_run(self):
        case = load_cases()["schedule-01"]
        task_id = case["task"]["task_id"]
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            write_json(directory / "run.json", {
                "model": "fixture",
                "tasks": {task_id: case["task"]},
                "attempts_per_task": 4,
            })
            for attempt in (0, 5, True):
                with self.subTest(attempt=attempt):
                    (directory / "attempts.jsonl").write_text(json_line({
                        "task_id": task_id,
                        "attempt": attempt,
                        "raw_output": json.dumps(case["reference"]),
                    }), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "ngoài khoảng 1–4"):
                        score(directory)
            self.assertFalse((directory / "summary.json").exists())

    def test_replay_keeps_unique_valid_schedules_and_records_reasons(self):
        case = load_cases()["schedule-01"]
        task_id = case["task"]["task_id"]
        original = case["reference"]["assignments"]
        outputs = [
            json.dumps({"assignments": original}),
            json.dumps({"assignments": dict(reversed(list(original.items())))}, indent=2),
            '{"assignments":{"TOAN":"T1","LY":"T2","ANH":"T1"}}',
            '{"assignments":{"TOAN":"T2","LY":"T3","ANH":"T1"}}',
        ]
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            write_json(directory / "run.json", {
                "model": "fixture",
                "tasks": {task_id: case["task"]},
                "attempts_per_task": len(outputs),
            })
            log = directory / "attempts.jsonl"
            raw_log = "".join(
                json_line({"task_id": task_id, "attempt": number, "raw_output": output})
                for number, output in enumerate(outputs, start=1)
            )
            log.write_text(raw_log, encoding="utf-8")

            summary = score(directory)
            self.assertEqual(
                summary["per_task"][task_id],
                {"generated": 4, "passed": 3, "failed": 1, "duplicates": 1, "kept": 2},
            )
            accepted = (directory / "accepted.jsonl").read_text(encoding="utf-8")
            rejected = (directory / "rejected.jsonl").read_text(encoding="utf-8")
            kept_rows = [json.loads(line) for line in accepted.splitlines()]
            rejected_rows = [json.loads(line) for line in rejected.splitlines()]
            self.assertEqual([row["attempt"] for row in kept_rows], [1, 4])
            self.assertEqual(
                [(row["attempt"], row["status"], row["disposition"]) for row in rejected_rows],
                [(2, "PASS", "duplicate"), (3, "FAIL", "verifier_fail")],
            )
            self.assertEqual(rejected_rows[1]["reason"], "Trùng ca giữa các môn.")
            self.assertEqual(score(directory), summary)
            self.assertEqual(log.read_text(encoding="utf-8"), raw_log)
            self.assertEqual((directory / "accepted.jsonl").read_text(encoding="utf-8"), accepted)
            self.assertEqual((directory / "rejected.jsonl").read_text(encoding="utf-8"), rejected)


if __name__ == "__main__":
    unittest.main()
