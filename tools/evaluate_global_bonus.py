"""Plan offline; --run requires a separately approved additional API allowance.

Never changes the original 650-request allowance or six-system benchmark.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
from unittest.mock import patch

from kb import benchmark, community_rag, config, global_rag, llm
from tools.run_lab import RedactedOutput

LEDGER = config.OUT / "bonus_request_budget.json"
RESULTS = config.OUT / "global_llm_eval.json"


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


class RequestAllowance:
    def __init__(self, path, maximum):
        self.path, self.lock, self.attempts = path, threading.Lock(), 0
        if not path.exists():
            raise ValueError("No additional API allowance approved; original 650-request budget is exhausted")
        self.ledger = json.loads(path.read_text(encoding="utf-8"))
        if self.ledger.get("approved_by") != "learner" or not self.ledger.get("approval_source"):
            raise ValueError("Additional allowance needs explicit learner approval")
        self.limit = min(maximum, self.ledger["authorized_additional_requests"] - self.ledger.get("used_requests", 0))
        if self.limit <= 0:
            raise ValueError("No approved additional requests remain")

    def wrap(self, provider):
        def bounded(*args, **kwargs):
            with self.lock:
                if self.attempts >= self.limit:
                    raise RuntimeError("Additional API allowance exhausted")
                self.attempts += 1
                self.ledger["used_requests"] = self.ledger.get("used_requests", 0) + 1
                # Persist before sending: interrupted/failed requests still count.
                save(self.path, self.ledger)
            return provider(*args, **kwargs)
        return bounded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--max-api-requests", type=int, default=32)
    args = parser.parse_args()
    partition = community_rag.build()
    questions = [q for q in benchmark.load_questions() if q["type"] == "aggregation"]
    count = len(partition["communities"])
    logical = count + len(questions) * (count + 2)
    plan = {"communities": count, "pages": partition["pages"], "aggregation_questions": len(questions),
            "uncached_logical_calls": logical, "suggested_attempt_cap": logical + 4,
            "status": "requires separately approved additional allowance"}
    if not args.run:
        save(config.OUT / "global_bonus_plan.json", plan)
        print(json.dumps(plan, indent=2))
        return
    if args.max_api_requests <= 0:
        parser.error("--max-api-requests must be positive")
    allowance = RequestAllowance(LEDGER, args.max_api_requests)
    secret = os.getenv("API_KEY") or os.getenv("OPENAI_API_KEY") or ""
    sys.stdout, sys.stderr = RedactedOutput(sys.stdout, secret), RedactedOutput(sys.stderr, secret)
    baseline_hash = hashlib.sha256(benchmark.RESULTS.read_bytes()).hexdigest()
    output = {"model": config.MODEL_STRONG, "method": "LLM community reports + rated map-reduce",
              "baseline_sha256": baseline_hash, "rows": []}
    try:
        with patch.dict(llm._PROVIDERS, {config.LLM_PROVIDER: allowance.wrap(llm._PROVIDERS[config.LLM_PROVIDER])}):
            notes = global_rag.load_notes()
            index = global_rag.compile_reports(partition, notes)
            output["index_usage"] = [r["usage"] for r in index["communities"]]
            for question in questions:
                captured = {}

                def answer(text):
                    captured.update(global_rag.answer(text, index, notes))
                    return captured

                row = benchmark.run_one("global_map_reduce", answer, question)
                row.update({k: captured.get(k) for k in ("map_trace", "communities", "invalid_map_responses")})
                output["rows"].append(row)
                save(RESULTS, output)
                print(f"{row['id']}: score={row['score']} error={row['error']}", flush=True)
                if row["error"]:
                    raise RuntimeError("Evaluation failed; saved partial results for diagnosis/resume")
    finally:
        output["api_attempts_this_run"] = allowance.attempts
        output["baseline_unchanged"] = hashlib.sha256(benchmark.RESULTS.read_bytes()).hexdigest() == baseline_hash
        save(RESULTS, output)
        print(f"Additional attempts: {allowance.attempts}/{allowance.limit}")


if __name__ == "__main__":
    main()
