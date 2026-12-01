# Global map-reduce: measured results

Supplemental real API evaluation; original 150 results unchanged.

| Question | Judge score | Page recall | Calls (excluding judge) | Input / output tokens | Invalid map JSON |
|---|---:|---:|---:|---:|---:|
| q07 | 0.5 | 100% | 9 | 17022 / 1849 | 0 |
| q21 | 1.0 | 100% | 9 | 15023 / 1265 | 0 |

Mean judged accuracy: **75%** (n=2). Flat: 75%; extractive community baseline: 75%; graph: 100% on the same questions.

Reports: 8; member pages: 110; validated findings: 126.

Index input/output tokens: 45538 / 63987.

Additional provider attempts: 28 in this run (hard cap 32). Original budget unchanged. Published-price estimates: input 405, output 1620, cache read 162 VND/1M; input assumed uncached. See [pricing](PRICING.md).

Estimated index cost: 122.101830 VND; two answer pipelines excluding judge: 18.022905 VND. Overall learner-reported paid total: USD 0.30 (all experiments, not this bonus alone).

## q07

Judge reason: It correctly notes betweenness uses `directed:true` and eigencentrality ignores direction, but it omits PageRank (which the reference says uses direction) and falsely claims only betweenness takes direction into account, while adding unverified closeness/degree claims.

Only betweenness centrality takes link direction into account, using `directed:true` [graph-nexus-features-graph-centrality]. Eigencentrality ignores link direction [graph-nexus-features-graph-centrality]. Closeness centrality ignores direction by including links of any direction with `direction:'any'` [graph-nexus-features-graph-centrality]. Degree centrality also ignores direction by including links of any direction with `direction:'any'` [graph-nexus-features-graph-centrality].

## q21

Judge reason: The answer lists the full set of unsupported languages from the reference, well beyond the required five, with no contradictions.

The WebGL renderer does not support languages including Bangla/Bengali, Burmese, Gujarati, Hindi, Kannada, Khmer, Lao, Malayalam, Marathi, Nepali, Odia, Punjabi, Sylheti, Tamil, Telugu, Thai, and Urdu. [graph-nexus-integrations-webgl]

## Interpretation

The rubric asks for community summaries and measurement on aggregation questions; it does not require beating flat for this bonus. This experiment implements and measures that path. Two questions do not establish general superiority. Exact note quotes validate provenance but not semantic entailment; notes and judge can be wrong. Coach awards the final points.

[Implementation, limits and reproduction](GLOBAL_MAP_REDUCE.md). Raw evidence is in out/global_llm_eval.json and out/global_community_reports.json.
