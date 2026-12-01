"""Summarize completed real benchmark evidence without making any API requests.

Run: python -m tools.report_evidence
Writes out/report_evidence.json and out/manual_review.md.
The review worksheet deliberately leaves the learner's verdicts empty.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from statistics import mean
from unittest.mock import patch

import numpy as np

from kb import config, graph_build, graph_rag, llm
from kb.crawl import load_pages
from kb.benchmark import load_questions, page_recall
from kb.retriever import get_retriever


def read_json(path, fallback):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else fallback


MANUAL_CASES = (("q01", "flat"), ("q09", "flat"), ("q11", "graph"),
                ("q18", "agentic"), ("q24", "flat"))


def write_manual_review(latest, questions):
    """Can run as soon as the five selected rows exist, before the full benchmark ends."""
    if not all((system, qid) in latest for qid, system in MANUAL_CASES):
        return False
    review_path = config.OUT / "manual_review.md"
    if review_path.exists():
        return True  # Preserve any human verdicts already entered in the worksheet.
    by_id = {q["id"]: q for q in questions}
    lines = ["# Learner's manual review", "", "Five real benchmark answers; fill your own verdict after reading the cited pages.",
             "No agreement rate has been claimed or simulated.", ""]
    for qid, system in MANUAL_CASES:
        q, row = by_id[qid], latest[system, qid]
        lines += [f"## {qid} / {system}", "", f"Question: {q['question']}", "",
                  f"Reference: {q['expected']}", "", "Answer:", "", row["answer"], "",
                  f"Judge score: {row['score']} — {row['reason']}", "",
                  "Retrieved/cited pages: " + ", ".join(row["pages"]), "",
                  "Learner score: ___ / Agree with judge: ___ / Evidence checked: ___", ""]
    review_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def main():
    path = config.OUT / "bench_results.jsonl"
    if not path.exists():
        raise SystemExit("Run the real benchmark first")
    latest = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        latest[row["system"], row["id"]] = row
    questions = load_questions()
    ids = sorted(q["id"] for q in questions)
    systems = ["closed_book", "flat", "agentic", "wiki", "graph", "hybrid"]
    if any((s, q) not in latest or latest[s, q].get("error") for s in systems for q in ids):
        raise SystemExit("Need 150 completed benchmark rows without system errors")
    results = {s: [latest[s, q] for q in ids] for s in systems}
    evidence = {"model": config.MODEL_STRONG, "n_questions": len(ids), "systems": {},
                "price_status": "published-rate estimates; source/FX/limits in out/pricing.json; total paid USD 0.30 is learner-reported"}
    for system, rows in results.items():
        typed = defaultdict(list)
        for row in rows:
            typed[row["type"]].append(row["score"])
        recall = [r["recall"] for r in rows if r.get("recall") is not None]
        evidence["systems"][system] = {
            "accuracy": mean(r["score"] for r in rows),
            "recall": mean(recall) if recall else None,
            "calls": mean(r["calls"] for r in rows),
            "input_tokens": mean(r["input_tokens"] for r in rows),
            "output_tokens": mean(r["output_tokens"] for r in rows),
            "estimated_cost_vnd_per_question": mean(r.get("cost_vnd", 0) for r in rows),
            "estimated_cost_usd_per_question": mean(r["cost_usd"] for r in rows),
            "accuracy_by_type": {t: mean(scores) for t, scores in sorted(typed.items())},
            "perfect_recall_but_imperfect_answer": [r["id"] for r in rows if r.get("recall") == 1 and r["score"] < 1],
        }
    rng = np.random.default_rng(17)
    draws = rng.integers(0, len(ids), size=(1000, len(ids)))
    flat = np.array([r["score"] for r in results["flat"]])
    evidence["paired_bootstrap_vs_flat"] = {}
    for s in systems:
        if s == "flat":
            continue
        delta = np.array([r["score"] for r in results[s]]) - flat
        ci = np.quantile(delta[draws].mean(axis=1), [0.025, 0.975])
        evidence["paired_bootstrap_vs_flat"][s] = {
            "difference": float(delta.mean()), "ci_95": ci.tolist(), "resamples": 1000, "seed": 17}
    evidence["index_costs"] = read_json(config.OUT / "index_costs.json", {})
    validation = read_json(config.OUT / "triple_validation.json", {})
    totals = Counter()
    for row in validation.values():
        for k, value in row.items():
            if isinstance(value, int) and not isinstance(value, bool):
                totals[k] += value
    evidence["triple_validation"] = dict(totals)
    reply_quality = Counter()
    cache = llm._load_cache()
    for page in load_pages():
        prompt = f"Title: {page['title']}\nSlug: {page['slug']}\n\n{page['markdown']}"
        key = llm._cache_key(f"{config.LLM_PROVIDER}:{config.MODEL_STRONG}", graph_build.EXTRACT_SYSTEM, prompt, 2500)
        cached = cache.get(key)
        if cached is None:
            reply_quality["missing_cache_entry"] += 1
        elif isinstance(llm.parse_json(cached["text"]), list):
            reply_quality["valid_json_array"] += 1
        else:
            reply_quality["malformed_or_non_array"] += 1
    evidence["triple_reply_quality"] = dict(reply_quality)
    g = graph_build.load()
    evidence["graph"] = {
        "nodes": len(g), "edges": g.number_of_edges(),
        "node_types": dict(Counter(d["type"] for _, d in g.nodes(data=True))),
        "relations": dict(Counter(d["relation"] for *_, d in g.edges(data=True))),
        "layers": dict(Counter(d["layer"] for *_, d in g.edges(data=True)))}
    evidence["agentic_traces"] = [{"id": r["id"], "type": r["type"], "steps": r.get("steps"),
                                    "sufficient": r.get("sufficient"), "trace": r.get("trace")}
                                   for r in results["agentic"]]
    conflict = next(q for q in questions if q["type"] == "conflict")
    with patch.object(config, "EMBED_MODEL", ""):
        get_retriever.cache_clear()
        seeds = graph_rag.seeds(conflict["question"], g)
        ablation = {"id": conflict["id"], "seeds": seeds}
        for name, cutoff in (("default", graph_rag.HUB_DEGREE), ("no_cutoff", float("inf"))):
            with patch.object(graph_rag, "HUB_DEGREE", cutoff):
                nodes, edges = graph_rag.expand(g, seeds)
            context, pages = graph_rag.textualize(g, conflict["question"], nodes, edges)
            ablation[name] = {"nodes": len(nodes), "edges": len(edges), "context_chars": len(context),
                              "pages": pages, "recall": page_recall(pages, conflict["gold_pages"])}
        evidence["conflict_graph_ablation"] = ablation
        get_retriever.cache_clear()
    evidence["break_even_token_coefficients"] = {}
    baseline = evidence["systems"]["flat"]
    for system in ("wiki", "graph"):
        row = evidence["systems"][system]
        index = evidence["index_costs"].get(system, {})
        evidence["break_even_token_coefficients"][system] = {
            "index_input": index.get("input_tokens"), "index_output": index.get("output_tokens"),
            "input_saved_per_question": baseline["input_tokens"] - row["input_tokens"],
            "output_saved_per_question": baseline["output_tokens"] - row["output_tokens"],
            "formula": "ceil((index_input*P_in+index_output*P_out)/(input_saved*P_in+output_saved*P_out)); only when denominator > 0"}
    (config.OUT / "report_evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_manual_review(latest, questions)
    print("Wrote out/report_evidence.json and out/manual_review.md (no API calls).")


if __name__ == "__main__":
    main()
