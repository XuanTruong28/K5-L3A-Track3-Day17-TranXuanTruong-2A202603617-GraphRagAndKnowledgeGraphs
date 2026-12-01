"""Evaluate the optional community summaries and hub ablation with a hard API cap.

This consumes the remaining allowance in out/request_budget.json; it never raises it.
Run only after approving spend: python -m tools.evaluate_extensions --run
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from unittest.mock import patch

from kb import benchmark, community_rag, config, graph_rag, llm
from tools.run_lab import RedactedOutput


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="execute actual API calls within the existing allowance")
    args = parser.parse_args()
    if not args.run:
        parser.error("pass --run only after approving API usage")
    budget_path = config.OUT / "request_budget.json"
    budget = json.loads(budget_path.read_text(encoding="utf-8"))
    limit = min(5, budget["remaining_request_limit"])
    if limit <= 0:
        raise SystemExit("No approved API requests remain")
    secret = os.getenv("API_KEY") or os.getenv("OPENAI_API_KEY") or ""
    sys.stdout = RedactedOutput(sys.stdout, secret)
    sys.stderr = RedactedOutput(sys.stderr, secret)
    provider = llm._PROVIDERS[config.LLM_PROVIDER]
    attempts = 0

    def bounded(*provider_args, **provider_kwargs):
        nonlocal attempts
        if attempts >= limit:
            raise RuntimeError("Approved request allowance exhausted")
        attempts += 1
        return provider(*provider_args, **provider_kwargs)

    output = {"model": config.MODEL_STRONG, "method": "Louvain + extractive summaries of existing LLM notes",
              "new_index_llm_calls": 0, "community_rows": []}
    try:
        index = community_rag.build()
        community_rag.save(index)
        output["communities"] = len(index["communities"])
        output["pages"] = index["pages"]
        questions = benchmark.load_questions()
        with patch.dict(llm._PROVIDERS, {config.LLM_PROVIDER: bounded}):
            conflict = next(q for q in questions if q["type"] == "conflict")
            with patch.object(graph_rag, "HUB_DEGREE", float("inf")):
                llm.reset_usage()
                ablation = graph_rag.answer(conflict["question"])
                usage = llm.reset_usage()
                ablation.update(id=conflict["id"], input_tokens=usage.input_tokens,
                                output_tokens=usage.output_tokens, calls=usage.calls)
                output["no_cutoff"] = ablation
            for q in questions:
                if q["type"] == "aggregation":
                    row = benchmark.run_one("community", community_rag.answer, q)
                    output["community_rows"].append(row)
                    print(f"Community evaluation: {q['id']} score={row['score']} error={row['error']}", flush=True)
    finally:
        output["api_attempts"] = attempts
        serialized = json.dumps(output, ensure_ascii=False, indent=2)
        if secret:
            serialized = serialized.replace(secret, "[REDACTED]")
        (config.OUT / "extensions_eval.json").write_text(serialized + "\n", encoding="utf-8")
        budget["extension_api_attempts"] = budget.get("extension_api_attempts", 0) + attempts
        budget["conservative_total_requests_used"] += attempts
        budget["remaining_request_limit"] -= attempts
        budget_path.write_text(json.dumps(budget, indent=2) + "\n", encoding="utf-8")
        print(f"Extension API attempts: {attempts}/{limit}; total reserved/used: {budget['conservative_total_requests_used']}/650", flush=True)


if __name__ == "__main__":
    main()
