"""Run the real lab pipeline after approving the API spend.

Example: python -m tools.run_lab --max-api-requests 650 --allow-unverified-pricing
The limit counts actual provider attempts, including retries; cache hits do not count.
This is a request limit, not a dollar limit. Set actual PRICE_* values when known.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
from unittest.mock import patch

from kb import benchmark, compile_wiki, config, graph_build, llm
from kb.crawl import load_pages


class RedactedOutput:
    def __init__(self, target, secret):
        self.target, self.secret = target, secret

    def write(self, text):
        return self.target.write(text.replace(self.secret, "[REDACTED]") if self.secret else text)

    def flush(self):
        self.target.flush()


def cached_usage(fn, pages, provider):
    """Recover logical index usage for materialized pages without spending again."""
    if not pages:
        return llm.Usage()

    def refuse_network(*args, **kwargs):
        raise RuntimeError("Missing original cache entry: cannot reconstruct cached indexing usage offline")

    llm.reset_usage()
    with patch.dict(llm._PROVIDERS, {provider: refuse_network}):
        llm.pmap(fn, pages)
    usage = llm.reset_usage()
    if usage.cached_calls != usage.calls or usage.calls < len(pages):
        raise RuntimeError("Cached indexing usage was not recovered completely")
    return usage


def save_index_cost(name, stats, reused):
    for field in ("calls", "input_tokens", "output_tokens"):
        stats[field] += getattr(reused, field)
    stats["llm_seconds"] = round(stats["llm_seconds"] + reused.seconds, 1)
    stats["cost_usd"] = round(stats["cost_usd"] + reused.cost_usd(), 6)
    stats["workers"] = config.WORKERS
    stats["price_status"] = "estimate using configured PRICE_*; verify against gateway billing"
    compile_wiki._save_index_cost(name, stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-api-requests", type=int, required=True)
    parser.add_argument("--allow-unverified-pricing", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--benchmark-only", action="store_true", help="reuse completed wiki/graph and only resume benchmark")
    args = parser.parse_args()
    if args.max_api_requests < 1 or args.workers < 1:
        parser.error("request limit and workers must be positive")
    provider = os.getenv("LLM_PROVIDER", config.LLM_PROVIDER)
    if provider != "openai":
        parser.error("this runner expects the configured OpenAI-compatible gateway")
    key = os.getenv("API_KEY") or os.getenv("OPENAI_API_KEY")
    base = os.getenv("API_BASE_URL") or os.getenv("OPENAI_BASE_URL")
    if not key or not base:
        parser.error("API_KEY and API_BASE_URL must be configured locally")
    if all(p == (0.0, 0.0) for p in config.PRICE.values()) and not args.allow_unverified_pricing:
        parser.error("zero prices are unverified; set real PRICE_* or explicitly allow unverified pricing")
    if os.getenv("LLM_NO_CACHE") == "1":
        parser.error("enable the cache before running the full lab")
    sys.stdout = RedactedOutput(sys.stdout, key)
    sys.stderr = RedactedOutput(sys.stderr, key)
    config.WORKERS = args.workers
    real_provider = llm._PROVIDERS[provider]
    requests, budget_lock = 0, threading.Lock()

    def limited_provider(*call_args, **call_kwargs):
        nonlocal requests
        with budget_lock:
            if requests >= args.max_api_requests:
                raise RuntimeError("API request budget exhausted; no more paid attempts allowed")
            requests += 1
        return real_provider(*call_args, **call_kwargs)

    pages = load_pages()
    try:
        with patch.dict(llm._PROVIDERS, {provider: limited_provider}):
            if not args.benchmark_only:
                old_notes = json.loads(compile_wiki.NOTES_FILE.read_text(encoding="utf-8")) \
                    if compile_wiki.NOTES_FILE.exists() else {}
                repair = [p for p in pages if p["slug"] in old_notes and not old_notes[p["slug"]].get("facts")]
                if repair:
                    print(f"Retrying invalid page notes: {len(repair)}", flush=True)
                    for page, notes in zip(repair, llm.pmap(compile_wiki.page_notes, repair)):
                        old_notes[page["slug"]] = notes
                    compile_wiki.NOTES_FILE.write_text(json.dumps(old_notes, ensure_ascii=False, indent=1), encoding="utf-8")
                reused_notes = [p for p in pages if p["slug"] in old_notes]
                print("FULL WIKI: 110 pages", flush=True)
                wiki = compile_wiki.build()
                usage = cached_usage(compile_wiki.page_notes, reused_notes, provider)
                save_index_cost("wiki", wiki, usage)
                print("WIKI COMPLETE:", json.dumps(wiki), flush=True)

                done_file = config.OUT / "triples_done.json"
                done = set(json.loads(done_file.read_text(encoding="utf-8"))) if done_file.exists() else set()
                reused_triples = [p for p in pages if p["slug"] in done]
                print("FULL GRAPH: 110 pages", flush=True)
                _, stats = graph_build.build()
                usage = cached_usage(graph_build.extract_triples, reused_triples, provider)
                # graph_build preserves previous totals on an entirely materialized rerun.
                if stats["calls"] == len(pages) and len(reused_triples) == len(pages):
                    usage = llm.Usage()
                save_index_cost("graph", stats, usage)
                print("GRAPH COMPLETE:", json.dumps(stats), flush=True)

            print("BENCHMARK SMOKE: flat/agentic on two questions", flush=True)
            benchmark.run(["flat", "agentic"], ["q01", "q11"])
            print("FULL BENCHMARK: 6 systems x 25 questions", flush=True)
            benchmark.run(["closed_book", "flat", "agentic", "wiki", "graph", "hybrid"])
            print(benchmark.report(), flush=True)
    finally:
        print(f"Actual API attempts in this invocation: {requests}/{args.max_api_requests}", flush=True)
    latest = {}
    for line in benchmark.RESULTS.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        latest[row["system"], row["id"]] = row
    if len(latest) != 150 or any(row.get("error") for row in latest.values()):
        raise SystemExit("Pipeline incomplete: inspect errors and rerun after resolving them")
    print("PIPELINE COMPLETE: 150 results, no system errors. Human report checks remain.")


if __name__ == "__main__":
    main()
