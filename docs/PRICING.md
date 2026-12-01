# Provider pricing and offline cost estimates

Checked 2026-12-01 for the exact route `chib/deepseek-v4.1-flash`.
[Vilao's official model page](https://vilao.ai/model/chib/deepseek-v4.1-flash)
identifies seller Chipu and display model `deepseek-v4.1-flash-1017`. Its published
Product/Offer JSON-LD gives these prices per million tokens:

| Type | VND / 1M tokens |
|---|---:|
| Input | 405 |
| Output | 1620 |
| Cache read | 162 |

The lab's PRICE_* variables and cost_usd columns require USD. For reporting we
divide VND by **26,170 VND/USD**, the Vietcombank USD sell rate read at
2026-12-01 17:17:12 ICT from its [official XML feed](https://portal.vietcombank.com.vn/Usercontrols/TVPortal.TyGia/pXML.aspx).
This is a reporting conversion, not the gateway's account settlement rate.
Both model tiers use input **0.01547573557508598** and output
**0.06190294230034391 USD / 1M tokens**.

The saved token usage does not separate provider-side cache reads. Consequently,
all saved input tokens use the uncached input price; 162 VND is recorded as the
provider's cache-read price but no cache discount is invented. Local cache replay
preserves logical usage and original latency for comparisons; replay itself makes
no paid request. Estimates describe running each configuration, not cash spent
replaying it locally.

`estimated_VND = (input_tokens * 405 + output_tokens * 1620) / 1_000_000`.
`estimated_USD = estimated_VND / 26170`.
System answer costs exclude the judge. Index costs are separate. Failed requests,
early probes and unrecorded billable usage cannot be recovered from successful
answer token counts. **The learner reports USD 0.30 paid for the overall run**;
this is recorded separately and is not forced to match summed answer estimates.

Prices were applied after the real run. Raw rows retain `price_at_run` and
`cost_usd_at_run` (the former zero placeholders); updated `price`, `cost_vnd` and
`cost_usd` are explicitly marked as post-hoc estimates. Scores, answers, recall,
tokens, traces and latencies are unchanged. The supplemental global evaluation
retains its pre-repricing benchmark fingerprint and records the new fingerprint.

Reproduce without paid calls, after configuring the matching model:

```powershell
python -m tools.reprice_results
python -m kb.benchmark --report
python -m tools.report_evidence
python -m tools.report_global_bonus
python -m tools.render_report
```

The evidence-analysis command requires the previously built local graph/cache;
these generated artifacts are excluded from Git as required by SUBMISSION.md.
`out/pricing.json` contains the reproducible pricing/FX snapshot.
