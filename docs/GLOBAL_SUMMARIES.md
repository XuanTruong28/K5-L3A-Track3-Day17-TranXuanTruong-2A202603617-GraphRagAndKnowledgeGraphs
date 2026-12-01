# Community-summary extension

This optional experiment keeps the original six-system benchmark unchanged. The two questions are selected by type == aggregation, not by expected answers.

## Method

1. Project the knowledge graph to Page nodes. RELATED uses its shared-concept weight; LINKS_TO contributes navigation edges.
2. Run weighted undirected Louvain with seed 17. Every page belongs to exactly one community.
3. Build each summary by round-robin extraction from existing LLM page notes, up to 24 distinct source-cited facts. No new indexing LLM calls.
4. Rank community summaries with BM25, select up to six, and attach the best raw passages from their member pages. Use the existing shared generator and judge.

This is the earlier extractive community-summary baseline. The subsequent LLM-report/map-reduce variant is implemented separately in `kb/global_rag.py`: [method](GLOBAL_MAP_REDUCE.md), [measured results](GLOBAL_BONUS_RESULTS.md). [Official method](https://microsoft.github.io/graphrag/query/global_search/).

## Coverage

110 pages; 8 communities; 0 additional indexing LLM calls.

| Community | Member pages | Extracted facts |
|---|---:|---:|
| community:000 | 36 | 24 |
| community:001 | 16 | 24 |
| community:002 | 15 | 24 |
| community:003 | 14 | 24 |
| community:004 | 12 | 24 |
| community:005 | 10 | 24 |
| community:006 | 5 | 24 |
| community:007 | 2 | 16 |

## Evaluation (aggregation subset only)

| Question | Community score | Recall | Input/output tokens | Error |
|---|---:|---:|---:|---|
| q07 | 0.5 | 100% | 2264 / 379 | none |
| q21 | 1.0 | 100% | 2051 / 180 | none |

| System | Mean judge score on these same two questions |
|---|---:|
| flat | 75% |
| agentic | 100% |
| wiki | 100% |
| graph | 100% |
| hybrid | 100% |
| community | 75% |

q07 remains partial: the answer mentions PageRank but misses the requested direction behaviour for betweenness and eigencentrality. q21 correctly enumerates unsupported WebGL languages. With n=2, this experiment does not establish a general improvement.

## Hub cutoff ablation

The separate no-cutoff answer to the conflict question still picks PDFKit and omits the built-in-writer contradiction. Direct source checking rates it 0.5; this is not another automatic judge call.

## Reproduction

Build without paid calls: python -m kb.community_rag. The saved evaluation is in out/extensions_eval.json; the evaluator is tools/evaluate_extensions.py.
This earlier experiment used the final five original approved provider attempts (including retries/cache effects), reaching 650/650. A later, separately approved LLM-report/map-reduce experiment used 28/32 additional attempts; see GLOBAL_BONUS_RESULTS.md.
Saved token costs have subsequently been repriced at 405 input / 1620 output VND per million tokens; provider cache-read price is 162 VND but cache-hit counts were not saved. See [pricing](PRICING.md). Scores and answers are unchanged.

## Example community summary

The following is an excerpt from the largest stored community, not a newly generated answer.

> Community 000: timeline-component, events-interaction, frameworks
> 36 source pages.
> - The React Timeline wrapper is imported as the named `Timeline` export from `graph-nexus/react`. [graph-nexus-timeline-react-api]
> - createTimeline(componentDefinition) creates a Nexus Timeline in the specified DOM element. [graph-nexus-timeline-js-api]
> - The Timeline is the timeline visualization component included in Graph Nexus. [graph-nexus-timeline-react-docs]
> - Nexus Timeline is a JavaScript library that lets you add Timeline components to web applications. [graph-nexus-timeline-js-timeline-basics]
> - Nexus Timeline events can be styled and customized with properties on the `Event` object, including `color` and `lineWidth`. [graph-nexus-timeline-react-events]
