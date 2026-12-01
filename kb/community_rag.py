"""Community-summary RAG extension (extractive, not Microsoft's full map-reduce).

Louvain partitions a page projection weighted by RELATED and LINKS_TO edges.
Each community receives a source-cited extractive summary of existing LLM notes.
Building the index makes no new LLM calls. Questions use the shared generator.
"""
from __future__ import annotations

import json
import re
from collections import Counter

import networkx as nx

from . import config, llm
from .flat_rag import generate
from .graph_build import load
from .retriever import Retriever, get_retriever, tokenize

INDEX = config.OUT / "community_index.json"


def build(g=None, notes=None) -> dict:
    g = load() if g is None else g
    if notes is None:
        notes = json.loads((config.OUT / "page_notes.json").read_text(encoding="utf-8"))
    pages = {n: d for n, d in g.nodes(data=True) if d.get("type") == "Page"}
    projection = nx.Graph()
    projection.add_nodes_from(sorted(pages))
    for u, v, d in g.edges(data=True):
        if u in pages and v in pages and u != v and d.get("relation") in {"RELATED", "LINKS_TO"}:
            weight = d.get("weight", 1)
            old = projection.get_edge_data(u, v, {}).get("weight", 0)
            projection.add_edge(u, v, weight=old + weight)
    groups = nx.community.louvain_communities(projection, seed=17, weight="weight") \
        if projection.number_of_edges() else [{n} for n in sorted(projection)]
    groups = sorted(groups, key=lambda nodes: (-len(nodes), sorted(nodes)))
    summaries = []
    for i, members in enumerate(groups):
        ordered = sorted(members, key=lambda n: (-projection.degree(n, weight="weight"), n))
        slugs = [n.removeprefix("page:") for n in ordered]
        topics = Counter(t for slug in slugs for t in notes.get(slug, {}).get("topics", []))
        facts, seen = [], set()
        # Round-robin keeps a large source page from filling the entire summary.
        for position in range(10):
            for slug in slugs:
                candidates = notes.get(slug, {}).get("facts", [])
                if position < len(candidates) and candidates[position] not in seen:
                    facts.append(f"- {candidates[position]} [{slug}]")
                    seen.add(candidates[position])
                    if len(facts) == 24:
                        break
            if len(facts) == 24:
                break
        heading = f"Community {i:03d}: " + ", ".join(t for t, _ in topics.most_common(3))
        text = heading + f"\n{len(slugs)} source pages.\n" + "\n".join(facts)
        summaries.append({"id": f"community:{i:03d}", "title": heading, "pages": slugs,
                          "facts": len(facts), "text": text})
    result = {"method": "Louvain page projection + extractive summaries of LLM notes",
              "seed": 17, "pages": len(pages), "communities": summaries,
              "index_llm_calls": 0}
    return result


def save(index: dict) -> None:
    INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def context(question: str, index: dict) -> tuple[str, list[str], list[str]]:
    chunks = [{"id": c["id"], "slug": c["id"], "text": c["text"]} for c in index["communities"]]
    selected = Retriever(chunks, use_embeddings=False).search(question, 6)
    lookup = {c["id"]: c for c in index["communities"]}
    source_pages = {slug for item in selected for slug in lookup[item["id"]]["pages"]}
    # Keep complete fact lines inside the summary budget.
    lines, used = [], 0
    for item in selected:
        for line in item["text"].splitlines():
            if used + len(line) + 1 <= 6000:
                lines.append(line)
                used += len(line) + 1
    retriever = get_retriever()
    scores = retriever.bm25.scores(tokenize(question))
    best = {}
    for chunk, score in zip(retriever.chunks, scores):
        slug = chunk["slug"]
        if slug in source_pages and (slug not in best or score > best[slug][0]):
            best[slug] = (score, chunk["text"])
    passages = []
    remaining = 8000
    for slug in sorted(best, key=lambda s: (-best[s][0], s))[:4]:
        block = f"[{slug}] {best[slug][1]}"
        passages.append(block[:remaining])
        remaining -= len(passages[-1]) + 2
        if remaining <= 0:
            break
    text = "Community summaries:\n" + "\n".join(lines) + "\n\nPassages:\n" + "\n\n".join(passages)
    cited = list(dict.fromkeys(s for s in re.findall(r"\[([a-z0-9-]+)\]", text) if s in source_pages))
    return text, cited, [c["id"] for c in selected]


def answer(question: str) -> dict:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    text, pages, communities = context(question, index)
    return {"answer": generate(question, text), "pages": pages, "communities": communities,
            "context_tokens": llm.approx_tokens(text)}


if __name__ == "__main__":
    index = build()
    save(index)
    print(f"Built {len(index['communities'])} summaries covering {index['pages']} pages; no new LLM calls.")
