# Submission audit - Day 17

Client date: 2026-12-01. This is an evidence checklist, not a grade awarded by the coach.

## Rubric coverage

| Criterion | Evidence | Status |
|---|---|---|
| Part 1, 5 points | REPORT section 1: 110 pages, section counts, longest/shortest, 16 near-duplicate pairs, frequent symbols and retrieval risks | Verified |
| Part 2, 15 points | Original offline tests; five fixed/heading comparisons with gold counts/names; breadcrumb/tokenizer explanation | Verified |
| Part 3, 15 points | Safe judge parsing; answer/stuck/budget stopping; real traces q01/q25/q24; 62 versus 25 logical calls with token differences | Verified |
| Part 4, 15 points | 110 notes, 22 cited wiki articles, closed topics, near-duplicates, PDF contradiction checked against source lines | Verified |
| Part 5, 15 points | 1,272 nodes / 4,491 edges; type/layer counts; 1,009 candidates, 2 rejected; three useful triples and one lost version constraint | Verified |
| Part 6, 10 points | Seed/BFS/hub tests; cited textualization; q11 default/no-cutoff graph sizes and actual answer comparison | Verified |
| Part 7, 20 points | Six systems x 25 latest valid results, per-type analysis, recall counterexamples, no finite token-cost break-even, five source checks | Verified; learner explicitly confirmed checking and approving the five cases on 2026-12-01 |
| Code/test quality, 5 points | 20 original tests; separate offline integration; no protected-file changes or hard-coded retrieval answers | Verified; original submission published, pricing update verified separately |
| Graph improvement bonus | On the specified eight questions, flat 87.5%, graph/hybrid 75% | Not earned; do not claim it |
| Community-summary bonus | Eight Louvain communities, 110 pages; LLM reports and rated map-reduce; real aggregation q07=0.5, q21=1.0, recall 100%, no errors | Implementation and measurement verified; final +5 awarded by coach |

The new global variant implements single-level LLM community reports and map-reduce; it does not implement the full Microsoft package or a hierarchical community tree. The original 150-result matrix is unchanged. See GLOBAL_MAP_REDUCE.md and GLOBAL_BONUS_RESULTS.md; GLOBAL_SUMMARIES.md preserves the earlier extractive baseline.

## Required submission files

- kb/*.py: implemented Part 2-7, optional similarity and community extension.
- REPORT.md: actual run and analysis, with accurate reviewer attribution.
- out/benchmark.md: six systems, 25 questions, zero latest system errors.
- out/index_costs.json: wiki/graph indexing call and token totals.
- New tools, requirements-report.txt and this documentation make the extra verification reproducible.
- out/REPORT.pdf: locally rendered copy for layout review, verified at three A4 pages.

Provider prices are now verified from the exact Vilao/Chipu route: 405 input, 1620 output, 162 cache-read VND/1M. USD uses a documented 26170 VND/USD reporting conversion. Saved tokens have been repriced offline; original zero run-time values remain in *_at_run fields. Input is conservatively treated as uncached because cache-hit counts were not saved. The learner reports USD 0.30 paid overall, separately from per-system estimates. See PRICING.md. Wiki/graph have negative per-query token savings and no finite break-even under this uncached model.

## Outstanding submission conditions

1. **Repository name:** SUBMISSION.md requires:

   K5-L3-Track3-DAY17-TranXuanTruong-2A202603617-AgentKnowledgeBase

   The current public origin is:

   XuanTruong28/K5-L3A-Track3-Day17-TranXuanTruong-2A202603617-GraphRagAndKnowledgeGraphs

   Public GitHub metadata was read successfully. Rename through the owner's repository settings, or obtain coach confirmation that the existing name is accepted. This audit has not changed any GitHub settings.

2. **Learner confirmation - completed:** Trần Xuân Trường explicitly confirmed checking and approving the five cases on 2026-12-01: q01=1, q09=1, q11=0.5, q18=0.5, q24=1. Preliminary source notes were prepared with assistant support; the learner's approval is separately recorded in out/manual_review.json. Agreement with the judge is 5/5. No coach grade has been claimed.

3. **Commit/push - completed:** the submission was published to the public personal origin on 2026-12-01, initially in commit 38c96e7. Pricing updates follow in a separate commit. No repository visibility change or collaborator invitation was performed. The repository name remains the learner's decision.

## Concrete commands when ready to submit

After renaming the GitHub repository, update the local origin:

```powershell
git remote set-url origin https://github.com/XuanTruong28/K5-L3-Track3-DAY17-TranXuanTruong-2A202603617-AgentKnowledgeBase.git
```

Run checks, review exactly what will be committed, then publish to the personal repo:

```powershell
python -m pytest -q --basetemp=out/pytest-submit
python -m tools.verify_offline
python -m tools.check_submission
git add -- kb tools README.md check_setup.py .env.example requirements-report.txt REPORT.md docs/GLOBAL_SUMMARIES.md docs/SUBMISSION_AUDIT.md out/benchmark.md out/index_costs.json
git diff --cached --name-only
git commit -m "Complete Day 17 knowledge-base lab"
git push -u origin HEAD
```

The source audit reports the naming mismatch until the remote is corrected. Do not stage .env, .env copies, out/cache, out/graph.*, data/wiki, local browser profiles or PDF dependencies. AGENTS.md and .vscode changes are user-owned and were not automatically staged by these commands.

## Verification without paid API calls

```powershell
python -m tools.report_evidence
python -m tools.check_submission
python -m tools.render_report
```

Optional PDF dependencies can be installed locally with:

```powershell
python -m pip install --target out/pdf-deps -r requirements-report.txt
```

The original approved request allowance remains at a conservative 650/650. The learner separately approved running the bonus; 28/32 additional attempts were used. No further paid calls are required to inspect saved results or prepare the submission.
