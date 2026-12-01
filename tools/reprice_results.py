"""Reprice saved tokens offline; preserve run-time prices and all experiment outputs."""
import hashlib
import json
import re

from kb import config


def main():
    out = config.OUT
    snapshot = json.loads((out / "pricing.json").read_text(encoding="utf-8"))
    assert snapshot["model"] == config.MODEL_STRONG == config.MODEL_FAST, "Pricing applies to this exact shared model only"
    rates = snapshot["per_million_tokens"]
    fx = snapshot["vnd_per_usd"]
    pin, pout = rates["input"] / fx, rates["output"] / fx

    def cost(row):
        return (row.get("input_tokens", 0) * rates["input"] + row.get("output_tokens", 0) * rates["output"]) / 1e6

    def reprice(row):
        row.setdefault("cost_usd_at_run", row.get("cost_usd"))
        if "price" in row:
            row.setdefault("price_at_run", row["price"])
            row["price"] = {tier: [pin, pout] for tier in row["price"]}
        row["cost_vnd"] = round(cost(row), 8)
        row["cost_usd"] = round(cost(row) / fx, 12)
        row["price_status"] = "post-hoc published-rate estimate; see out/pricing.json"

    def save(path, obj):
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    path = out / "bench_results.jsonl"
    before = path.read_bytes()
    rows = [json.loads(line) for line in before.decode("utf-8").splitlines()]
    immutable = [{k: v for k, v in r.items() if k not in {"price", "cost_usd", "cost_vnd", "price_status", "price_at_run", "cost_usd_at_run"}} for r in rows]
    for row in rows:
        reprice(row)
    assert immutable == [{k: v for k, v in r.items() if k not in {"price", "cost_usd", "cost_vnd", "price_status", "price_at_run", "cost_usd_at_run"}} for r in rows]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    index = json.loads((out / "index_costs.json").read_text(encoding="utf-8"))
    for row in index.values():
        reprice(row)
        row["price_usd_per_1m"] = [pin, pout]
    save(out / "index_costs.json", index)
    extensions = json.loads((out / "extensions_eval.json").read_text(encoding="utf-8"))
    for row in extensions["community_rows"] + [extensions["no_cutoff"]]:
        reprice(row)
    save(out / "extensions_eval.json", extensions)
    reports = json.loads((out / "global_community_reports.json").read_text(encoding="utf-8"))
    for report in reports["communities"]:
        reprice(report["usage"])
    save(out / "global_community_reports.json", reports)
    evaluation = json.loads((out / "global_llm_eval.json").read_text(encoding="utf-8"))
    evaluation.setdefault("baseline_sha256_before_repricing", evaluation["baseline_sha256"])
    evaluation["baseline_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    evaluation["posthoc_repricing_only"] = True
    evaluation["index_usage"] = [r["usage"] for r in reports["communities"]]
    for row in evaluation["rows"]:
        reprice(row)
    save(out / "global_llm_eval.json", evaluation)
    # Modify only prices in the local environment. Never print or serialize keys.
    env = config.ROOT / ".env"
    text = env.read_text(encoding="utf-8")
    for key, value in {"PRICE_STRONG_IN": pin, "PRICE_STRONG_OUT": pout,
                       "PRICE_FAST_IN": pin, "PRICE_FAST_OUT": pout}.items():
        line = f"{key}={value:.15g}"
        text = re.sub(rf"(?m)^{key}=.*$", line, text) if re.search(rf"(?m)^{key}=", text) else text + "\n" + line
    env.write_text(text, encoding="utf-8")
    latest = {(r["system"], r["id"]): r for r in rows}
    for system in sorted({r["system"] for r in rows}):
        selected = [r for (s, _), r in latest.items() if s == system]
        print(f"{system}: VND/query={sum(r['cost_vnd'] for r in selected)/len(selected):.6f}; USD/query={sum(r['cost_usd'] for r in selected)/len(selected):.10f}")
    print("Repricing complete; scores/answers/tokens unchanged; no API calls. Original zero prices retained in *_at_run fields.")


if __name__ == "__main__":
    main()
