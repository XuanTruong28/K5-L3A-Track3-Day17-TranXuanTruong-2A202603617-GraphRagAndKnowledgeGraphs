# Benchmark results

25 questions · generator = MODEL_STRONG (`chib/deepseek-v4.1-flash`) · judge = same model, judge cost excluded

prices (USD per 1M tokens in / out, as recorded per row): strong 0.0154757 / 0.0619029 · fast 0.0154757 / 0.0619029

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 42% | 0% | 15.31 | 1.0 | 70 / 977 | 0.00006155 | 0 |
| flat | 94% | 93% | 2.95 | 1.0 | 1048 / 202 | 0.00002874 | 0 |
| agentic | 96% | 92% | 6.59 | 2.5 | 2583 / 462 | 0.00006860 | 0 |
| wiki | 90% | 96% | 3.32 | 1.0 | 2337 / 225 | 0.00005010 | 0 |
| graph | 82% | 100% | 2.93 | 1.0 | 2788 / 209 | 0.00005610 | 0 |
| hybrid | 82% | 100% | 3.20 | 1.0 | 2828 / 219 | 0.00005730 | 0 |

## Published-price estimate

Source: [chib/deepseek-v4.1-flash](https://vilao.ai/model/chib/deepseek-v4.1-flash) (2026-12-01). VND per 1M tokens: input 405; output 1620; cache read 162. USD conversion: 26170 VND/USD ([Vietcombank](https://portal.vietcombank.com.vn/Usercontrols/TVPortal.TyGia/pXML.aspx)).

Post-hoc list-price estimate from saved successful-call token counts; all input priced as uncached because provider cache-hit token counts were not saved. System costs exclude judge, failed attempts and earlier probes; not an invoice reconciliation.

Learner-reported total paid for the overall run: USD 0.30. This total is separate from the successful-call estimates below; no equal allocation or forced reconciliation.

| system | estimated VND / query | estimated USD / query |
|---|---:|---:|
| closed_book | 1.610653 | 0.00006155 |
| flat | 0.752215 | 0.00002874 |
| agentic | 1.795316 | 0.00006860 |
| wiki | 1.311179 | 0.00005010 |
| graph | 1.468222 | 0.00005610 |
| hybrid | 1.499585 | 0.00005730 |

## Accuracy by question type

| type | closed_book | flat | agentic | wiki | graph | hybrid |
|---|---|---|---|---|---|---|
| aggregation (n=2) | 25% | 75% | 100% | 100% | 100% | 100% |
| conflict (n=1) | 0% | 50% | 50% | 100% | 50% | 50% |
| cross_component (n=3) | 33% | 100% | 100% | 67% | 83% | 83% |
| multi_hop (n=4) | 62% | 88% | 88% | 88% | 75% | 75% |
| single_hop (n=13) | 35% | 100% | 100% | 92% | 81% | 81% |
| unanswerable (n=2) | 100% | 100% | 100% | 100% | 100% | 100% |

## One-off indexing cost

| index | LLM calls | tokens in / out | LLM time (s) | cost (USD) |
|---|---|---|---|---|
| wiki | 133 | 219884 / 320062 | 2726.5 | 0.02321565 |
| graph | 110 | 143312 / 406092 | 3148.6 | 0.02735615 |

## Per-question scores

| id | type | closed_book | flat | agentic | wiki | graph | hybrid |
|---|---|---|---|---|---|---|---|
| q01 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q02 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q03 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| q04 | single_hop | 0.5 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 |
| q05 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q06 | multi_hop | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q07 | aggregation | 0.5 | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 |
| q08 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q09 | cross_component | 0.5 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 |
| q10 | cross_component | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q11 | conflict | 0.0 | 0.5 | 0.5 | 1.0 | 0.5 | 0.5 |
| q12 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 0.5 |
| q13 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q14 | cross_component | 0.5 | 1.0 | 1.0 | 1.0 | 0.5 | 0.5 |
| q15 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q16 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 0.5 | 1.0 |
| q17 | multi_hop | 0.5 | 1.0 | 1.0 | 1.0 | 0.5 | 0.5 |
| q18 | multi_hop | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 |
| q19 | single_hop | 0.5 | 1.0 | 1.0 | 0.5 | 0.0 | 0.0 |
| q20 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q21 | aggregation | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q22 | single_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q23 | multi_hop | 0.5 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q24 | unanswerable | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q25 | unanswerable | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |

Prices are recorded per row; post-hoc repriced rows preserve original values in price_at_run/cost_usd_at_run. See out/pricing.json for published rates, FX and estimation limitations. Latency = max(wall time, recorded LLM time): cache hits replay the original call latency.
