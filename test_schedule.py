import json
from pathlib import Path
import subprocess
import sys
import unittest

from schedule import load_cases, make_prompt, verify


class ScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases()
        cls.first_task = cls.cases["schedule-01"]["task"]

    def test_all_reference_answers_pass(self):
        for task_id, case in self.cases.items():
            with self.subTest(task=task_id):
                verdict = verify(case["task"], json.dumps(case["reference"]))
                self.assertEqual(verdict.status, "PASS")

    def test_another_valid_schedule_passes(self):
        output = '{"assignments":{"ANH":"T1","LY":"T3","TOAN":"T2"}}'
        self.assertEqual(verify(self.first_task, output).status, "PASS")

    def test_invalid_schedules_fail_with_reason(self):
        samples = [
            ("", "đối tượng JSON hợp lệ"),
            ('```json\n{"assignments":{}}\n```', "đối tượng JSON hợp lệ"),
            ('{"assignments":{},"extra":true}', "đúng một khóa assignments"),
            ('{"assignments":[]}', "mã môn → mã ca"),
            ('{"assignments":{"TOAN":"T1","LY":"T2","VAN":"T3"}}', "Mã môn thiếu ['ANH']. Mã môn thừa ['VAN']."),
            ('{"assignments":{"TOAN":"T4","LY":"T2","ANH":"T3"}}', "Ca của môn TOAN"),
            ('{"assignments":{"TOAN":1,"LY":"T2","ANH":"T3"}}', "Ca của môn TOAN"),
            ('{"assignments":{"TOAN":"T1","LY":"T2","ANH":"T1"}}', "Trùng ca"),
            ('{"assignments":{"TOAN":"T3","TOAN":"T1","LY":"T2","ANH":"T3"}}', "Khóa JSON bị lặp 'TOAN'"),
            ('{"assignments":{},"assignments":{"TOAN":"T1","LY":"T2","ANH":"T3"}}', "Khóa JSON bị lặp 'assignments'"),
        ]
        for raw_output, reason in samples:
            with self.subTest(output=raw_output):
                verdict = verify(self.first_task, raw_output)
                self.assertEqual(verdict.status, "FAIL")
                self.assertIn(reason, verdict.reason)

    def test_reversed_prerequisite_fails_even_without_slot_conflict(self):
        task = self.cases["schedule-02"]["task"]
        output = '{"assignments":{"TOAN":"T3","TIN":"T2","ANH":"T4","LY":"T5"}}'
        verdict = verify(task, output)
        self.assertEqual(verdict.status, "FAIL")
        self.assertEqual(verdict.reason, "Môn TOAN phải học trước môn TIN.")

    def test_prompt_only_exposes_task_data(self):
        prompt = make_prompt(self.first_task)
        expected = {key: value for key, value in self.first_task.items() if key != "task_id"}
        self.assertEqual(json.loads(prompt[prompt.index("{"):]), expected)

    def test_cli_emits_json_and_distinct_exit_codes(self):
        script = Path(__file__).with_name("schedule.py")
        samples = [
            ("schedule-01", json.dumps(self.cases["schedule-01"]["reference"]), 0,
             "PASS", "Lịch thỏa tất cả ràng buộc."),
            ("schedule-01", '{"assignments":{"TOAN":"T3","TOAN":"T1","LY":"T2","ANH":"T3"}}', 1,
             "FAIL", "Khóa JSON bị lặp 'TOAN'."),
            ("schedule-02", '{"assignments":{"TOAN":"T3","TIN":"T2","ANH":"T4","LY":"T5"}}', 1,
             "FAIL", "Môn TOAN phải học trước môn TIN."),
            ("schedule-01", '{"assignments":{"TOAN":"T1","LY":"T2","ANH":"T3"}}\n'
             '{"assignments":{"TOAN":"T2","LY":"T3","ANH":"T1"}}', 1,
             "FAIL", "Output phải là một đối tượng JSON hợp lệ."),
        ]
        for task_id, raw_output, expected_code, expected_status, expected_reason in samples:
            with self.subTest(task=task_id, output=raw_output):
                command = [sys.executable, str(script), "verify", task_id]
                result = subprocess.run(command, input=raw_output, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected_code, result.stderr)
                self.assertEqual(json.loads(result.stdout), {
                    "status": expected_status,
                    "reason": expected_reason,
                })


if __name__ == "__main__":
    unittest.main()
