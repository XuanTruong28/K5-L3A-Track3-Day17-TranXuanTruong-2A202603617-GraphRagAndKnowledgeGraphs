"""Additional offline integration checks. Run: python -m tools.verify_offline.

Uses synthetic model replies in an isolated directory; these are NOT benchmark results.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import networkx as nx

from kb import agentic_rag, benchmark, community_rag, compile_wiki, config, graph_build, graph_rag, llm
from kb.chunking import heading_chunks
from kb.retriever import BM25, get_retriever, rrf


def main():
    # Exercise gateway aliases without sending requests or using real credentials.
    for aliases in (True, False):
        env = {"API_KEY": "offline-alias" if aliases else "",
               "API_BASE_URL": "https://alias.invalid/v1" if aliases else "",
               "OPENAI_API_KEY": "offline-legacy", "OPENAI_BASE_URL": "https://legacy.invalid/v1"}
        with patch.dict("os.environ", env), patch("openai.OpenAI") as client:
            client.return_value.chat.completions.create.return_value = SimpleNamespace(
                usage=SimpleNamespace(prompt_tokens=3, completion_tokens=2),
                choices=[SimpleNamespace(message=SimpleNamespace(content="reply"))])
            assert llm._openai("synthetic-model", "system", "prompt", 100) == ("reply", 3, 2)
            client.assert_called_once_with(api_key=env["API_KEY"] or env["OPENAI_API_KEY"],
                                           base_url=env["API_BASE_URL"] or env["OPENAI_BASE_URL"],
                                           timeout=120.0, max_retries=0)
            request = client.return_value.chat.completions.create.call_args.kwargs
            assert request["model"] == "synthetic-model"

    pages = [
        {"slug": "guide", "title": "Guide", "section": "basics", "next": "export",
         "links": ["export"], "symbols": ["Chart.load", "Chart.export"],
         "markdown": "# Guide\n\n## Export\n\nChart.export requires Chart.load first.\n\nUnicode: tiếng Việt ✓."},
        {"slug": "export", "title": "Export", "section": "features", "next": "",
         "links": ["guide"], "symbols": ["Chart.load", "Chart.export"],
         "markdown": "# Export\n\nCall Chart.load before Chart.export. Export supports images."},
    ]
    question = {"id": "synthetic", "type": "single_hop", "question": "What does Chart.export require?",
                "expected": "Chart.load must be called first.", "gold_pages": ["guide"]}
    seen_prompts = []

    def stub(system, prompt):
        seen_prompts.append((system, prompt))
        if system == compile_wiki.NOTES_SYSTEM:
            return json.dumps({"summary": "Export setup", "topics": ["export", "invalid"],
                               "facts": ["Chart.export requires Chart.load first."]})
        if system == compile_wiki.COMPILE_SYSTEM:
            assert "[guide]" in prompt and "[export]" in prompt
            return "# Export\n\n## Prerequisites\n\n- Chart.export requires Chart.load. [guide] [export]"
        if system == graph_build.EXTRACT_SYSTEM:
            quote = "Chart.export requires Chart.load first." if "Slug: guide" in prompt else "Call Chart.load before Chart.export."
            return json.dumps([{"head": "Chart.export", "head_type": "Method", "relation": "REQUIRES",
                                "tail": "Chart.load", "tail_type": "Method", "evidence": quote}])
        if system == agentic_rag.JUDGE_SYSTEM:
            return '{"sufficient": true, "action": "answer"}'
        if system == benchmark.JUDGE_SYSTEM:
            return '{"score": 1, "reason": "synthetic plumbing check only"}'
        return "Chart.export requires Chart.load first. [guide]"

    assert BM25([]).scores(["unknown"]) == []
    assert BM25([[], []]).scores(["unknown"]) == [0.0, 0.0]
    assert rrf([]) == []
    assert rrf([[1, 1]], k=0) == [(1, 1.0)]
    md = "# Demo\n\n## Code\n\n```js\n" + "x();\n\n" * 100 + "```\n\nTail."
    chunks = heading_chunks({"slug": "code", "title": "Demo", "markdown": md}, max_chars=80)
    assert all(c["text"].count("```") % 2 == 0 for c in chunks)
    assert len(chunks) >= 2
    long = heading_chunks({"slug": "long", "title": "Long", "markdown": "word " * 1000}, max_chars=100)
    assert len(long) > 1 and all(len(c["text"].split("\n\n", 1)[1]) <= 100 for c in long)

    with tempfile.TemporaryDirectory(prefix="offline-verify-", dir=config.OUT) as tmp:
        root = Path(tmp)
        wiki = root / "wiki"
        wiki.mkdir()
        budgets = []

        def retry_provider(model, system, prompt, max_tokens):
            budgets.append(max_tokens)
            if len(budgets) == 1:
                raise llm.EmptyCompletionError("synthetic empty final output")
            return "recovered", 3, 2

        with (patch.dict("os.environ", {"LLM_PROVIDER": "openai", "LLM_NO_CACHE": ""}),
              patch.dict(llm._PROVIDERS, {"openai": retry_provider}),
              patch.object(llm, "_cache", {}), patch.object(llm, "_CACHE_FILE", root / "retry-cache.jsonl"),
              patch.object(llm.time, "sleep", lambda seconds: None)):
            assert llm.chat("synthetic retry", max_tokens=500) == "recovered"
            assert budgets == [500, 2048]
            assert llm.chat("synthetic retry", max_tokens=500) == "recovered"
            assert budgets == [500, 2048]  # cached recovery incurs no extra provider attempt
        with (patch.dict("os.environ", {"LLM_PROVIDER": "stub", "EMBED_MODEL": ""}),
              patch.object(config, "OUT", root), patch.object(config, "WIKI_DIR", wiki),
              patch.object(config, "EMBED_MODEL", ""), patch.object(llm, "STUB", stub),
              patch("kb.crawl.load_pages", return_value=pages),
              patch.object(compile_wiki, "load_pages", return_value=pages),
              patch.object(graph_build, "load_pages", return_value=pages),
              patch.object(compile_wiki, "NOTES_FILE", root / "notes.json"),
              patch.object(graph_build, "TRIPLE_FILE", root / "triples.jsonl"),
              patch.object(benchmark, "RESULTS", root / "bench_results.jsonl"),
              patch.object(benchmark, "REPORT", root / "benchmark.md")):
            get_retriever.cache_clear()
            compile_wiki._wiki_retriever.cache_clear()
            graph_rag.graph.cache_clear()
            try:
                wiki_stats = compile_wiki.build()
                g, graph_stats = graph_build.build()
                assert wiki_stats["pages"] == 2 and graph_stats["calls"] == 2
                assert graph_build.load().number_of_edges() == g.number_of_edges()
                notes = json.loads((root / "notes.json").read_text(encoding="utf-8"))
                community_index = community_rag.build(g, notes)
                members = [slug for c in community_index["communities"] for slug in c["pages"]]
                assert sorted(members) == ["export", "guide"] and len(members) == len(set(members))
                with patch.object(community_rag, "INDEX", root / "communities.json"):
                    community_rag.save(community_index)
                    community_answer = community_rag.answer(question["question"])
                assert community_answer["answer"] and set(community_answer["pages"]) <= {"guide", "export"}
                with patch.object(graph_rag, "graph", return_value=g):
                    seeds = graph_rag.seeds("How does Chart.export work?", g, k_pages=0)
                    assert seeds == ["sym:Chart.export"]
                    assert graph_rag.seeds("chart.exporting", g, k_pages=0) == []
                    rows = [benchmark.run_one(name, fn, question) for name, fn in benchmark._systems().items()]
                assert len(rows) == 6 and not any(r["error"] for r in rows)
                assert all(r["pages"] for r in rows if r["system"] != "closed_book")
                benchmark.RESULTS.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
                assert "hybrid" in benchmark.report()
                assert (root / "benchmark.md").read_text(encoding="utf-8")
                for malformed in ("[]", "null", '{"action": [], "sufficient": "false"}'):
                    with patch.object(llm, "STUB", lambda s, p, reply=malformed: reply):
                        verdict = agentic_rag.judge("?", {}, [])
                        assert verdict["action"] == "answer" and verdict["sufficient"] is False
                for raw_score in (None, "NaN", "Infinity", [], {}):
                    with patch.object(llm, "STUB", lambda s, p, score=raw_score: json.dumps({"score": score})):
                        assert benchmark.judge(question, "answer")["score"] == 0.0
                evidence = {str(i): {"slug": f"page-{i}", "text": "x" * 10000} for i in range(3)}
                context = agentic_rag._context(evidence)
                assert len(context) <= agentic_rag.MAX_EVIDENCE_CHARS
                assert context.startswith("[page-") and "[page-2]" in context
                similar = nx.MultiDiGraph()
                for name in ("a", "b"):
                    similar.add_node(name, type="Feature")
                    for i in range(3):
                        similar.add_edge(name, f"page:{i}", relation="MENTIONED_IN")
                assert graph_build.similar_layer(similar) == 1
                assert similar.has_edge("a", "b") and similar.has_edge("b", "a")
            finally:
                get_retriever.cache_clear()
                compile_wiki._wiki_retriever.cache_clear()
                graph_rag.graph.cache_clear()
    print("PASS: six-system offline integration, Unicode, sources, malformed replies, context budget and similarity.")
    print("Synthetic replies were isolated and removed; no real benchmark was generated.")


if __name__ == "__main__":
    main()
