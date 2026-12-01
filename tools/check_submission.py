"""Read-only local submission audit. No API requests, commits, or pushes.

Run: python -m tools.check_submission
Exit 1 means a rubric/submission condition still needs attention, not a pytest failure.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from kb import config, graph_build
from kb.benchmark import load_questions
from kb.crawl import load_pages


def git(*args, binary=False):
    result = subprocess.run(["git", *args], cwd=config.ROOT, capture_output=True, check=True)
    return result.stdout if binary else result.stdout.decode("utf-8", "replace")


def main():
    findings = []

    def check(name, ok, detail):
        findings.append((name, "VERIFIED" if ok else "GAP", detail))

    def warning(name, detail):
        findings.append((name, "NEEDS CONFIRMATION", detail))

    pages = load_pages()
    questions = load_questions()
    systems = {"closed_book", "flat", "agentic", "wiki", "graph", "hybrid"}
    expected = {(s, q["id"]) for s in systems for q in questions}
    latest = {}
    for line in (config.OUT / "bench_results.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        latest[row["system"], row["id"]] = row
    check("Corpus/questions", len(pages) == 110 and len(questions) == 25, "110 source pages, 25 original questions")
    check("Real benchmark coverage", set(latest) == expected and not any(r.get("error") for r in latest.values()),
          "150 latest results across six systems, no latest system errors")
    for rel in ("REPORT.md", "out/benchmark.md", "out/index_costs.json"):
        path = config.ROOT / rel
        check(rel, path.exists() and path.stat().st_size > 0, "required submission artifact")
    costs = json.loads((config.OUT / "index_costs.json").read_text(encoding="utf-8"))
    check("Full index costs", all(n in costs and costs[n]["calls"] > 0 for n in ("wiki", "graph")), "wiki and graph recorded")
    g = graph_build.load()
    check("Full graph", sum(d.get("type") == "Page" for _, d in g.nodes(data=True)) == 110,
          f"{len(g)} nodes, {g.number_of_edges()} edges")
    articles = [p for p in config.WIKI_DIR.glob("*.md") if p.name not in {"index.md", "_lint.md"}]
    check("Full wiki", len(articles) == 22 and all(p.read_text(encoding="utf-8").strip() for p in articles), "22 nonempty articles")
    protected = git("diff", "HEAD", "--name-only", "--", "tests", "data/questions.json").strip()
    check("Protected files", not protected, "tests/ and data/questions.json unchanged from HEAD")
    tracked_env = git("ls-files", "--", ".env").strip()
    ignored = subprocess.run(["git", "check-ignore", ".env"], cwd=config.ROOT, capture_output=True).returncode == 0
    check("Environment file", not tracked_env and ignored, ".env ignored and untracked")

    secrets = {os.getenv(n, "").encode("utf-8") for n in
               ("API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "AWS_BEARER_TOKEN_BEDROCK") if len(os.getenv(n, "")) > 8}
    pattern = re.compile(rb"sk-[A-Za-z0-9_-]{24,}")
    matches = []
    for raw in git("ls-files", "--cached", "--others", "--exclude-standard", "-z", binary=True).split(b"\0"):
        if not raw:
            continue
        relative = raw.decode("utf-8", "replace")
        path = config.ROOT / relative
        if path.is_file() and path.resolve().is_relative_to(config.ROOT.resolve()):
            body = path.read_bytes()
            if any(s in body for s in secrets) or pattern.search(body):
                matches.append(relative)
    check("Submission secret scan", not matches, "no configured credential or long sk-token in tracked/unignored files" if not matches else ", ".join(matches))

    objects = git("rev-list", "--objects", "--all").splitlines()
    ids = [line.split(" ", 1)[0] for line in objects]
    response = subprocess.run(["git", "cat-file", "--batch"], cwd=config.ROOT,
                              input=("\n".join(ids) + "\n").encode(), capture_output=True, check=True).stdout
    offset, history_matches, blobs = 0, [], 0
    for oid in ids:
        end = response.index(b"\n", offset)
        header = response[offset:end].split()
        size = int(header[2])
        content = response[end + 1:end + 1 + size]
        offset = end + 1 + size + 1
        if header[1] == b"blob":
            blobs += 1
            if any(s in content for s in secrets) or pattern.search(content):
                history_matches.append(oid)
    check("Available Git history secret scan", not history_matches,
          f"{blobs} unique reachable blobs scanned; contents/keys never printed" if not history_matches else "credential-like data found; inspect privately")

    report = config.ROOT / "REPORT.md"
    manifest_path = config.OUT / "report_render_manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        fresh = manifest["report_sha256"] == hashlib.sha256(report.read_bytes()).hexdigest()
        pdf = config.OUT / "REPORT.pdf"
        fresh = fresh and manifest["pdf_sha256"] == hashlib.sha256(pdf.read_bytes()).hexdigest()
        check("Report <= 4 pages", fresh and manifest["pages"] <= 4, f"fresh rendered PDF: {manifest['pages']} pages; visual QA performed separately")
    else:
        warning("Report layout", "render the current report before final submission")
    review = json.loads((config.OUT / "manual_review.json").read_text(encoding="utf-8"))
    check("Five source reviews", review["n"] == 5 and review["agreements"] == 5, "scores and evidence recorded")
    if not review.get("learner_confirmation"):
        warning("Learner's own manual check", "assistant source review exists; learner confirmation has not been simulated")
    else:
        approved = all(e.get("learner_score") in (0, 0.5, 1) for e in review["entries"])
        check("Learner's own manual check", approved and bool(review.get("confirmed_by")),
              "explicit learner confirmation recorded for the five scores")
    if all(tuple(p) == (0, 0) for p in config.PRICE.values()):
        warning("USD prices", "placeholders disclosed; token-based no-break-even conclusion remains valid")
    elif (config.OUT / "pricing.json").exists():
        prices = json.loads((config.OUT / "pricing.json").read_text(encoding="utf-8"))
        expected_prices = tuple(prices["per_million_tokens"][k] / prices["vnd_per_usd"] for k in ("input", "output"))
        check("Provider prices", all(abs(actual - expected) < 1e-12 for pair in config.PRICE.values()
                                     for actual, expected in zip(pair, expected_prices)),
              "405/1620/162 VND per 1M; documented USD conversion; cache-hit counts unavailable; learner-reported total USD 0.30")
    origin = git("config", "--get", "remote.origin.url").strip()
    name = urlsplit(origin).path.rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
    wanted = "K5-L3-Track3-DAY17-TranXuanTruong-2A202603617-AgentKnowledgeBase"
    check("Repository naming", name == wanted, f"required by SUBMISSION.md: {wanted}")
    check("Personal origin", "VinUni-AI20k" not in origin, "origin must not be the class Student repository")
    pending = git("status", "--porcelain", "--", "kb", "tools", "docs", "REPORT.md", "README.md", "out", ".env.example", ".gitignore").strip()
    try:
        synchronized = git("rev-parse", "HEAD").strip() == git("rev-parse", "@{upstream}").strip()
    except subprocess.CalledProcessError:
        synchronized = False
    if pending or not synchronized:
        warning("Commit / publication", "submission changes need commit/push or upstream verification")
    else:
        check("Commit / publication", True, "submission paths clean; HEAD equals upstream tracking ref; verify live remote separately")
    for name, status, detail in findings:
        print(f"[{status}] {name}: {detail}")
    if any(status == "GAP" for _, status, _ in findings):
        raise SystemExit("GAPS FOUND: see the concrete submission conditions above; no full-mark guarantee.")
    print("LOCAL CHECKS VERIFIED; external/human confirmations listed above remain separate.")


if __name__ == "__main__":
    main()
