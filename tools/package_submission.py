"""Build a reviewable local submission ZIP; exclude secrets and runtime caches."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

from kb import config  # Load local environment without printing its contents.


def main():
    root = Path(__file__).resolve().parents[1]
    listed = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=root).decode("utf-8").splitlines()
    paths = set()
    for name in listed:
        p = Path(name)
        if ((p.parts[0] in {"kb", "tools", "tests", "docs"} or name.startswith("data/raw/"))
                and "__pycache__" not in p.parts) or (len(p.parts) == 1 and (
                    p.suffix == ".md" or name in {".gitignore", ".env.example", "check_setup.py"}
                    or name.startswith("requirements"))):
            paths.add(name)
    for name in ("benchmark.md", "index_costs.json", "REPORT.pdf", "extensions_eval.json",
                 "community_index.json", "global_community_reports.json", "global_llm_eval.json", "pricing.json"):
        if (root / "out" / name).exists():
            paths.add("out/" + name)
    secrets = [v.encode() for v in (os.getenv("API_KEY"), os.getenv("OPENAI_API_KEY")) if v and len(v) > 8]
    entries = []
    for name in sorted(paths):
        content = (root / name).read_bytes()
        if any(secret in content for secret in secrets):
            raise ValueError(f"Secret detected in {name}; archive not built")
        entries.append({"path": name, "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()})
    archive = root / "out/K5-L3-Track3-DAY17-TranXuanTruong-2A202603617-AgentKnowledgeBase.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for entry in entries:
            z.write(root / entry["path"], entry["path"])
        z.writestr("SUBMISSION_MANIFEST.json", json.dumps(entries, indent=2))
    manifest = {"archive": archive.name, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "files": entries}
    (root / "out/submission_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Packaged {len(entries)} files; configured credentials excluded; no commit/push")


if __name__ == "__main__":
    main()
