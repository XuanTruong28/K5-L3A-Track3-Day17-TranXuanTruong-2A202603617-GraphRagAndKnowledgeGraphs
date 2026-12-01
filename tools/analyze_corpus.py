"""Reproducible corpus/retrieval measurements without LLM calls.

Run: python -m tools.analyze_corpus. Outputs out/offline_analysis.{json,md}.
"""
from __future__ import annotations

import json
from collections import Counter
from unittest.mock import patch

import networkx as nx

from kb import config, graph_rag
from kb.benchmark import load_questions, page_recall
from kb.compile_wiki import find_near_duplicates
from kb.crawl import load_pages
from kb.graph_build import derived_layer, deterministic_layer
from kb.retriever import get_retriever


def main():
    pages, questions = load_pages(), load_questions()
    ordered = sorted(pages, key=lambda p: (len(p["markdown"]), p["slug"]))
    symbols = Counter(symbol for page in pages for symbol in set(page["symbols"]))
    g = nx.MultiDiGraph()
    deterministic_layer(g, pages)
    derived_layer(g)
    data = {
        "mode": "offline; BM25 only; graph deterministic + derived; no answer accuracy measured",
        "sections": dict(sorted(Counter(p["section"] for p in pages).items())),
        "shortest": {"slug": ordered[0]["slug"], "chars": len(ordered[0]["markdown"])},
        "longest": {"slug": ordered[-1]["slug"], "chars": len(ordered[-1]["markdown"])},
        "top_symbols": symbols.most_common(15),
        "duplicates": find_near_duplicates(pages),
        "retrieval": [],
        "graph": {"nodes": len(g), "edges": g.number_of_edges(),
                  "node_types": dict(Counter(d["type"] for _, d in g.nodes(data=True))),
                  "relations": dict(Counter(d["relation"] for *_, d in g.edges(data=True))),
                  "layers": dict(Counter(d["layer"] for *_, d in g.edges(data=True)))},
    }
    with patch.object(config, "EMBED_MODEL", ""):
        get_retriever.cache_clear()
        try:
            for q in questions:
                row = {"id": q["id"], "type": q["type"], "gold_pages": q["gold_pages"]}
                for strategy in ("fixed", "heading"):
                    retrieved = list(dict.fromkeys(c["slug"] for c in get_retriever(strategy).search(q["question"], 6)))
                    row[strategy] = {"pages": retrieved, "recall": page_recall(retrieved, q["gold_pages"])}
                data["retrieval"].append(row)
            conflict = next((q for q in questions if q["type"] == "conflict"), None)
            if conflict:
                start = graph_rag.seeds(conflict["question"], g)
                data["graph_ablation"] = {"id": conflict["id"], "seeds": start}
                for name, cutoff in (("default", graph_rag.HUB_DEGREE), ("no_cutoff", float("inf"))):
                    with patch.object(graph_rag, "HUB_DEGREE", cutoff):
                        nodes, edges = graph_rag.expand(g, start)
                    _, used = graph_rag.textualize(g, conflict["question"], nodes, edges)
                    data["graph_ablation"][name] = {"nodes": len(nodes), "edges": len(edges),
                                                  "pages_in_context": used,
                                                  "recall": page_recall(used, conflict["gold_pages"])}
        finally:
            get_retriever.cache_clear()
    target = config.OUT / "offline_analysis.json"
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Offline measurements", "", data["mode"], "", "## Corpus", "",
             "| section | pages |", "|---|---|",
             *[f"| {s} | {n} |" for s, n in data["sections"].items()], "",
             f"Shortest: {data['shortest']['slug']} ({data['shortest']['chars']} characters).",
             f"Longest: {data['longest']['slug']} ({data['longest']['chars']} characters).",
             f"Near-duplicate pages mapped to canonical pages: {len(data['duplicates'])}.", "",
             "## Top symbols (number of pages)", "", "| symbol | pages |", "|---|---|",
             *[f"| {s} | {n} |" for s, n in data["top_symbols"]], "",
             "## Top-6 chunk retrieval (gold-page recall)", "",
             "| id | type | fixed | heading |", "|---|---|---|---|"]
    fmt = lambda value: "N/A" if value is None else f"{value:.0%}"
    for row in data["retrieval"]:
        lines.append(f"| {row['id']} | {row['type']} | {fmt(row['fixed']['recall'])} | {fmt(row['heading']['recall'])} |")
    for strategy in ("fixed", "heading"):
        values = [r[strategy]["recall"] for r in data["retrieval"] if r[strategy]["recall"] is not None]
        lines += ["", f"{strategy} mean recall over {len(values)} answerable questions: {sum(values) / len(values):.2%}."]
    lines += ["", "## Graph without LLM extraction", "", "```json",
              json.dumps(data["graph"], indent=2), "```", "", "## Hub cutoff ablation (no LLM)", "",
              "```json", json.dumps(data.get("graph_ablation", {}), indent=2), "```", "",
              "These results measure retrieval and graph structure only. They do not replace the six-system LLM benchmark."]
    (config.OUT / "offline_analysis.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {target} and out/offline_analysis.md (no LLM calls).")


if __name__ == "__main__":
    main()
