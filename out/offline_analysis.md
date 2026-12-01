# Offline measurements

offline; BM25 only; graph deterministic + derived; no answer accuracy measured

## Corpus

| section | pages |
|---|---|
| about | 5 |
| basics | 8 |
| best-practices | 7 |
| examples | 13 |
| features | 12 |
| graph-nexus | 3 |
| installing | 10 |
| integrations | 6 |
| site | 1 |
| timeline-js | 24 |
| timeline-react | 21 |

Shortest: examples-teammessages (105 characters).
Longest: graph-nexus-timeline-js-api (41246 characters).
Near-duplicate pages mapped to canonical pages: 16.

## Top symbols (number of pages)

| symbol | pages |
|---|---|
| Chart.load | 12 |
| Chart.layout | 10 |
| Chart.foreground | 8 |
| Graph.neighbours | 6 |
| Chart.expand | 6 |
| Chart.merge | 6 |
| Chart.setProperties | 6 |
| Chart.options | 6 |
| Chart.serialize | 5 |
| Chart.filter | 5 |
| Chart.show | 5 |
| Chart.export | 5 |
| Chart.getItem | 5 |
| GraphNexus.create | 5 |
| TimeBarEvents | 5 |

## Top-6 chunk retrieval (gold-page recall)

| id | type | fixed | heading |
|---|---|---|---|
| q01 | single_hop | 100% | 100% |
| q02 | single_hop | 100% | 100% |
| q03 | single_hop | 100% | 100% |
| q04 | single_hop | 100% | 100% |
| q05 | single_hop | 100% | 100% |
| q06 | multi_hop | 100% | 100% |
| q07 | aggregation | 100% | 100% |
| q08 | single_hop | 100% | 100% |
| q09 | cross_component | 50% | 50% |
| q10 | cross_component | 50% | 50% |
| q11 | conflict | 67% | 100% |
| q12 | single_hop | 100% | 100% |
| q13 | single_hop | 100% | 100% |
| q14 | cross_component | 100% | 100% |
| q15 | single_hop | 100% | 100% |
| q16 | single_hop | 100% | 100% |
| q17 | multi_hop | 100% | 100% |
| q18 | multi_hop | 50% | 50% |
| q19 | single_hop | 100% | 100% |
| q20 | single_hop | 100% | 100% |
| q21 | aggregation | 100% | 100% |
| q22 | single_hop | 100% | 100% |
| q23 | multi_hop | 100% | 100% |
| q24 | unanswerable | N/A | N/A |
| q25 | unanswerable | N/A | N/A |

fixed mean recall over 23 answerable questions: 92.03%.

heading mean recall over 23 answerable questions: 93.48%.

## Graph without LLM extraction

```json
{
  "nodes": 398,
  "edges": 1398,
  "node_types": {
    "Page": 110,
    "Section": 11,
    "Symbol": 266,
    "Object": 11
  },
  "relations": {
    "IN_SECTION": 110,
    "LINKS_TO": 347,
    "NEXT": 95,
    "MENTIONS": 434,
    "RELATED": 156,
    "MEMBER_OF": 256
  },
  "layers": {
    "deterministic": 1242,
    "derived": 156
  }
}
```

## Hub cutoff ablation (no LLM)

```json
{
  "id": "q11",
  "seeds": [
    "page:graph-nexus-integrations-third-party-libraries",
    "page:graph-nexus-about-security",
    "page:graph-nexus-basics-architecture"
  ],
  "default": {
    "nodes": 22,
    "edges": 35,
    "pages_in_context": [
      "graph-nexus",
      "graph-nexus-features-pdf-export",
      "graph-nexus-api",
      "graph-nexus-installing-using-graph-nexus-with-plain-javascript",
      "graph-nexus-installing-using-graph-nexus-with-rollup",
      "graph-nexus-installing-using-graph-nexus-with-webpack",
      "graph-nexus-features-chart-export",
      "graph-nexus-best-practices-cross-origin-images-cors",
      "graph-nexus-integrations-third-party-libraries",
      "graph-nexus-about-security",
      "graph-nexus-basics-architecture",
      "graph-nexus-best-practices-obfuscation-requirements",
      "graph-nexus-integrations-webgl",
      "graph-nexus-installing-installing-graph-nexus",
      "site",
      "graph-nexus-api-signatures",
      "graph-nexus-about-performance",
      "graph-nexus-best-practices-image-formats",
      "graph-nexus-basics-map-mode"
    ],
    "recall": 1.0
  },
  "no_cutoff": {
    "nodes": 122,
    "edges": 181,
    "pages_in_context": [
      "graph-nexus",
      "graph-nexus-features-pdf-export",
      "graph-nexus-api",
      "graph-nexus-installing-using-graph-nexus-with-plain-javascript",
      "graph-nexus-installing-using-graph-nexus-with-rollup",
      "graph-nexus-installing-using-graph-nexus-with-webpack",
      "graph-nexus-features-chart-export",
      "graph-nexus-timeline-js-export",
      "graph-nexus-best-practices-cross-origin-images-cors",
      "graph-nexus-integrations-third-party-libraries",
      "graph-nexus-basics-map-mode",
      "graph-nexus-about-accessibility",
      "graph-nexus-about-alpha-beta-features",
      "graph-nexus-about-deprecation-process",
      "graph-nexus-about-performance",
      "graph-nexus-about-security",
      "graph-nexus-api-signatures",
      "graph-nexus-basics-architecture",
      "graph-nexus-basics-chart-basics",
      "graph-nexus-basics-combos",
      "graph-nexus-basics-events-basics",
      "graph-nexus-basics-layout-basics",
      "graph-nexus-basics-loading-data",
      "graph-nexus-basics-time-bar",
      "graph-nexus-best-practices-asynchronous-javascript",
      "graph-nexus-best-practices-coding-and-testing-tips",
      "graph-nexus-best-practices-image-formats",
      "graph-nexus-best-practices-obfuscation-requirements",
      "graph-nexus-best-practices-resizing-components",
      "graph-nexus-best-practices-troubleshooting",
      "graph-nexus-features-3d-view",
      "graph-nexus-features-aggregate-links",
      "graph-nexus-features-combos-concepts"
    ],
    "recall": 1.0
  }
}
```

These results measure retrieval and graph structure only. They do not replace the six-system LLM benchmark.
