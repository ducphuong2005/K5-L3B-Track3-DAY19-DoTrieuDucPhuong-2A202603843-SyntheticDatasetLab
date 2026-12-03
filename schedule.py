"""Environment một lượt và verifier cho bài xếp lịch học cá nhân."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sys


TASKS_PATH = Path(__file__).with_name("schedule_tasks.json")
PROMPT_RULES = """Xếp lịch học theo dữ liệu bên dưới.
- slots liệt kê các ca theo thứ tự từ sớm đến muộn.
- courses cho biết các ca được phép của từng môn. Xếp mỗi môn đúng một lần.
- Mỗi ca chỉ được xếp tối đa một môn.
- Với mỗi cặp [A, B] trong before, ca của môn A phải sớm hơn ca của môn B.
- Chỉ trả về một đối tượng JSON có khóa assignments. Giá trị của assignments
  là một đối tượng ánh xạ mã môn đến mã ca. Dùng chuỗi cho mã ca và mỗi mã môn
  chỉ làm khóa một lần. Không thêm lời giải thích hay hàng rào Markdown.
"""


@dataclass(frozen=True)
class Verdict:
    status: str
    reason: str


def load_cases() -> dict:
    """Đọc các task và lời giải tham chiếu để dùng khi kiểm thử."""
    cases = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    return {case["task"]["task_id"]: case for case in cases}


def make_prompt(task: dict) -> str:
    return f"{PROMPT_RULES}\n{json.dumps(task, ensure_ascii=False, indent=2)}"


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Khóa JSON bị lặp {key!r}.")
        result[key] = value
    return result


def verify(task: dict, raw_output: str) -> Verdict:
    try:
        output = json.loads(raw_output, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, RecursionError):
        return Verdict("FAIL", "Output phải là một đối tượng JSON hợp lệ.")
    except ValueError as error:
        return Verdict("FAIL", str(error))

    if not isinstance(output, dict) or output.keys() != {"assignments"}:
        return Verdict("FAIL", "Output phải có đúng một khóa assignments.")

    assignments = output["assignments"]
    if not isinstance(assignments, dict):
        return Verdict("FAIL", "assignments phải là đối tượng mã môn → mã ca.")

    courses = task["courses"]
    if assignments.keys() != courses.keys():
        missing = sorted(courses.keys() - assignments.keys())
        extra = sorted(assignments.keys() - courses.keys())
        return Verdict("FAIL", f"Mã môn thiếu {missing}. Mã môn thừa {extra}.")

    for course, allowed_slots in courses.items():
        slot = assignments[course]
        if not isinstance(slot, str) or slot not in allowed_slots:
            return Verdict("FAIL", f"Ca của môn {course} phải thuộc {allowed_slots}.")

    if len(set(assignments.values())) != len(assignments):
        return Verdict("FAIL", "Trùng ca giữa các môn.")

    slot_order = {slot: index for index, slot in enumerate(task["slots"])}
    for first, second in task["before"]:
        if slot_order[assignments[first]] >= slot_order[assignments[second]]:
            return Verdict("FAIL", f"Môn {first} phải học trước môn {second}.")

    return Verdict("PASS", "Lịch thỏa tất cả ràng buộc.")


def main() -> int:
    cases = load_cases()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prompt", "verify"))
    parser.add_argument("task_id", choices=cases)
    args = parser.parse_args()
    task = cases[args.task_id]["task"]

    if args.command == "prompt":
        print(make_prompt(task))
        return 0

    try:
        verdict = verify(task, sys.stdin.read())
    except UnicodeDecodeError:
        verdict = Verdict("FAIL", "Output không đọc được dưới dạng văn bản.")
    print(json.dumps(asdict(verdict), ensure_ascii=False))
    return 0 if verdict.status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
