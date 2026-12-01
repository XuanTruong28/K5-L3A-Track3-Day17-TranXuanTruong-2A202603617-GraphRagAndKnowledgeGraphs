# Global GraphRAG with LLM community reports

## Implementation

`kb/global_rag.py` extends the existing extractive community baseline. It uses
the same weighted Louvain partition (seed 17), covering 110 pages in eight
communities. This is a single-level implementation, not the complete Microsoft
GraphRAG indexing package or a hierarchical community tree.

The design follows the community-report, rated-intermediate-point and reduction
stages described in [Microsoft's Global Search documentation](https://microsoft.github.io/graphrag/query/global_search/).

1. Compile one LLM report per community from existing page-note facts. Keep at
   most 16 findings, each with its source slug and an exact copied note fact.
   Invalid sources/evidence are rejected. Reports are saved incrementally and
   fingerprinted by partition, note facts, compiler prompt and model.
2. Map each query across all eight reports. Supply each report plus up to 16
   BM25-selected original note facts from its member pages. Each map returns
   at most four useful points with a relevance score and source evidence.
   Evidence must appear in the supplied report or supporting facts. Malformed
   responses, invalid sources, nonfinite scores and invented quotes are rejected.
3. Rank points by relevance, deduplicate, and pack whole cited points within
   a 14,000-character context. The same generator as flat RAG reduces the points
   to an answer. The existing benchmark judge grades the answer.

Queries receive no gold pages or reference answers. Reference answers are used
only by the judge. Question selection uses `type == aggregation`. The original
six-system matrix remains unchanged; supplemental results live separately.

Exact note evidence validates provenance, not semantic entailment. Page notes
are themselves LLM outputs and can omit source details. The two aggregation
questions are a small sample, and the generator and judge share a model family.

## Reproduction and spending guard

```powershell
python -m tools.verify_global_offline
python -m tools.evaluate_global_bonus
# Paid run only with a separately approved allowance recorded locally:
python -m tools.evaluate_global_bonus --run --max-api-requests 32
```

An uncached run needs eight report calls plus two sets of eight map calls,
one reduction and one judge: 28 logical calls. The approved additional cap is
32 provider attempts, including failures/retries, persisted before each request.
The original 650-request ledger is preserved. Cached replies do not consume a
new provider attempt. A partial run resumes through the LLM cache and saved
reports. Saved token costs are repriced at the published Vilao/Chipu rates;
see [pricing, FX and billing limitations](PRICING.md). Original run-time prices
remain recorded separately, while scores and answers stay unchanged.

Artifacts: `out/global_community_reports.json`, `out/global_llm_eval.json`.
The latter records answers, judge reasons, recall, tokens, map traces, indexing
usage, actual request count and the original benchmark hash.

## Other bonus: graph improvement

The required `multi_hop + cross_component + conflict` group has eight questions.
The saved flat score is 87.5%; graph/hybrid score 75%. Even a perfect graph score
of 100% improves on this fixed baseline by only 12.5 percentage points, below
the rubric's 15-point threshold. This bonus is not earned. No baseline scores,
questions or grading rules are changed to manufacture an improvement.
