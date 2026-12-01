"""Summarize saved real bonus evaluation; makes no API calls."""
import json
from kb import config


def main():
    evaluation = json.loads((config.OUT / "global_llm_eval.json").read_text(encoding="utf-8"))
    index = json.loads((config.OUT / "global_community_reports.json").read_text(encoding="utf-8"))
    rows = evaluation["rows"]
    if len(rows) != 2 or any(row["error"] for row in rows) or not evaluation.get("baseline_unchanged"):
        raise ValueError("Real aggregation evaluation is incomplete, failed or changed the baseline")
    lines = ["# Global map-reduce: measured results", "", "Supplemental real API evaluation; original 150 results unchanged.", "",
             "| Question | Judge score | Page recall | Calls (excluding judge) | Input / output tokens | Invalid map JSON |",
             "|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['score']} | {r['recall']:.0%} | {r['calls']} | {r['input_tokens']} / {r['output_tokens']} | {r['invalid_map_responses']} |")
    mean = sum(r["score"] for r in rows) / len(rows)
    lines += ["", f"Mean judged accuracy: **{mean:.0%}** (n=2). Flat: 75%; extractive community baseline: 75%; graph: 100% on the same questions.", "",
              f"Reports: {len(index['communities'])}; member pages: {sum(len(c['pages']) for c in index['communities'])}; validated findings: {sum(len(c['findings']) for c in index['communities'])}.", "",
              f"Index input/output tokens: {sum(c['usage']['input_tokens'] for c in index['communities'])} / {sum(c['usage']['output_tokens'] for c in index['communities'])}.", "",
              f"Additional provider attempts: {evaluation['api_attempts_this_run']} in this run (hard cap 32). Original budget unchanged. Published-price estimates: input 405, output 1620, cache read 162 VND/1M; input assumed uncached. See [pricing](PRICING.md).",
              "", f"Estimated index cost: {sum(c['usage'].get('cost_vnd', 0) for c in index['communities']):.6f} VND; "
              f"two answer pipelines excluding judge: {sum(r.get('cost_vnd', 0) for r in rows):.6f} VND. Overall learner-reported paid total: USD 0.30 (all experiments, not this bonus alone).", ""]
    for r in rows:
        lines += [f"## {r['id']}", "", f"Judge reason: {r['reason']}", "", r["answer"], ""]
    lines += ["## Interpretation", "", "The rubric asks for community summaries and measurement on aggregation questions; it does not require beating flat for this bonus. This experiment implements and measures that path. Two questions do not establish general superiority. Exact note quotes validate provenance but not semantic entailment; notes and judge can be wrong. Coach awards the final points.", "",
              "[Implementation, limits and reproduction](GLOBAL_MAP_REDUCE.md). Raw evidence is in out/global_llm_eval.json and out/global_community_reports.json.", ""]
    target = config.ROOT / "docs/GLOBAL_BONUS_RESULTS.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved measured bonus report: accuracy={mean:.0%}, questions={len(rows)}")


if __name__ == "__main__":
    main()
