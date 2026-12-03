"""Sinh dữ liệu xếp lịch bằng Qwen GGUF và chấm lại từ log JSONL."""

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

from schedule import load_cases, make_prompt, verify


CHAT_TEMPLATE = "<|im_start|>user\n{0}<|im_end|>\n<|im_start|>assistant\n{1}"
SAMPLING = {"max_tokens": 72, "top_k": 40, "top_p": 0.9, "repeat_penalty": 1.0, "n_batch": 128}


def json_line(value) -> str:
    return json.dumps(value, ensure_ascii=False) + "\n"


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


@contextmanager
def open_model(weights: Path, threads: int):
    from gpt4all import GPT4All

    with TemporaryDirectory(prefix="lab19-model-") as directory:
        model_file = Path(directory) / "qwen.gguf"
        model_file.symlink_to(weights.resolve())
        with GPT4All(model_file.name, model_path=model_file.parent, allow_download=False,
                     device="cpu", n_threads=threads, n_ctx=2048) as model:
            yield model


def generate(args) -> dict:
    weights = args.gguf.resolve()
    with weights.open("rb") as model_file:
        digest = file_digest(model_file, "sha256").hexdigest()
    tasks = {task_id: case["task"] for task_id, case in load_cases().items()}
    config = {
        "model": args.model_name,
        "weights_sha256": digest,
        "backend": "gpt4all",
        "backend_version": version("gpt4all"),
        "device": "cpu",
        "threads": args.threads,
        "context_size": 2048,
        "sampling": dict(SAMPLING, temp=args.temperature),
        "chat_template": CHAT_TEMPLATE,
        "prompts": {task_id: make_prompt(task) for task_id, task in tasks.items()},
    }

    with open_model(weights, args.threads) as model:
        def complete(task: dict) -> str:
            with model.chat_session(system_prompt="", prompt_template=CHAT_TEMPLATE):
                return model.generate(config["prompts"][task["task_id"]], **config["sampling"])

        return write_run(args.output, tasks, args.attempts, config, complete)


def sample(args) -> dict:
    tasks = {task_id: case["task"] for task_id, case in load_cases().items()}
    rng = random.Random(args.seed)
    config = {
        "model": "weighted-slot-sampler",
        "backend": "python.random",
        "python_version": sys.version.split()[0],
        "seed": args.seed,
        "weight_if_unused": 3,
        "weight_if_used": 1,
    }

    def complete(task: dict) -> str:
        assignments = {}
        used = set()
        for course, slots in task["courses"].items():
            weights = [config["weight_if_used"] if slot in used else config["weight_if_unused"] for slot in slots]
            slot = rng.choices(slots, weights=weights, k=1)[0]
            assignments[course] = slot
            used.add(slot)
        return json.dumps({"assignments": assignments}, ensure_ascii=False)

    return write_run(args.output, tasks, args.attempts, config, complete)


def write_run(directory: Path, tasks: dict, attempts: int, config: dict, complete) -> dict:
    config.update({
        "attempts_per_task": attempts,
        "started_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tasks": tasks,
    })
    directory.mkdir(parents=True, exist_ok=False)
    write_json(directory / "run.json", config)
    with (directory / "attempts.jsonl").open("x", encoding="utf-8") as log:
        for attempt in range(1, attempts + 1):
            for task_id, task in tasks.items():
                raw_output = complete(task)
                log.write(json_line({"task_id": task_id, "attempt": attempt, "raw_output": raw_output}))
                log.flush()
                print(f"{task_id} · lượt {attempt}/{attempts}", file=sys.stderr, flush=True)
    return score(directory)


def score(directory: Path) -> dict:
    config = json.loads((directory / "run.json").read_text(encoding="utf-8"))
    tasks = config["tasks"]
    attempts_per_task = config["attempts_per_task"]
    per_task = {task_id: Counter() for task_id in tasks}
    seen_attempts = set()
    seen_schedules = set()
    accepted = []
    rejected = []
    with (directory / "attempts.jsonl").open(encoding="utf-8") as log:
        for line in log:
            row = json.loads(line)
            task_id = row["task_id"]
            attempt = row["attempt"]
            if type(attempt) is not int or not 1 <= attempt <= attempts_per_task:
                raise ValueError(f"Lượt {attempt!r} của {task_id} nằm ngoài khoảng 1–{attempts_per_task}.")
            attempt_id = (task_id, attempt)
            if attempt_id in seen_attempts:
                raise ValueError(f"Lượt chạy bị lặp {attempt_id!r}.")
            seen_attempts.add(attempt_id)
            task = tasks[task_id]
            verdict = verify(task, row["raw_output"])
            counts = per_task[task_id]
            counts["generated"] += 1
            row.update({"task": task, "status": verdict.status, "reason": verdict.reason})
            if verdict.status == "FAIL":
                counts["failed"] += 1
                row["disposition"] = "verifier_fail"
                rejected.append(row)
                continue

            counts["passed"] += 1
            assignments = json.loads(row["raw_output"])["assignments"]
            schedule = (task_id, tuple(sorted(assignments.items())))
            if schedule in seen_schedules:
                counts["duplicates"] += 1
                row.update({"disposition": "duplicate", "reason": "Trùng lịch với mẫu đã giữ của cùng task."})
                rejected.append(row)
                continue

            seen_schedules.add(schedule)
            counts["kept"] += 1
            row["disposition"] = "kept"
            accepted.append(row)

    fields = ("generated", "passed", "failed", "duplicates", "kept")
    summary = {
        "model": config["model"],
        "task_count": len(tasks),
        "planned_attempts": len(tasks) * attempts_per_task,
        **{field: sum(count[field] for count in per_task.values()) for field in fields},
        "rejected": len(rejected),
        "per_task": {task_id: {field: count[field] for field in fields} for task_id, count in per_task.items()},
    }
    for filename, rows in (("accepted.jsonl", accepted), ("rejected.jsonl", rejected)):
        (directory / filename).write_text("".join(map(json_line, rows)), encoding="utf-8")
    write_json(directory / "summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("--gguf", type=Path, required=True)
    run.add_argument("--model-name", default="Qwen2.5-Coder-3B-Instruct")
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--attempts", type=int, default=4)
    run.add_argument("--temperature", type=float, default=0.7)
    run.add_argument("--threads", type=int, default=4)
    baseline = commands.add_parser("sample")
    baseline.add_argument("--output", type=Path, required=True)
    baseline.add_argument("--attempts", type=int, default=4)
    baseline.add_argument("--seed", type=int, default=19)
    replay = commands.add_parser("score")
    replay.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command != "score" and args.attempts < 1:
        parser.error("Cần ít nhất một lượt mỗi task.")
    if args.command == "run" and (args.threads < 1 or not 0 <= args.temperature <= 2):
        parser.error("Cần ít nhất một thread. Temperature phải nằm trong [0, 2].")

    try:
        if args.command == "run":
            summary = generate(args)
        elif args.command == "sample":
            summary = sample(args)
        else:
            summary = score(args.directory)
    except (OSError, ValueError, KeyError, ImportError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
