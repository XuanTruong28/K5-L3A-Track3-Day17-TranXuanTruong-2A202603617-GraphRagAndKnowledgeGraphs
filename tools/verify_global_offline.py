"""Synthetic integration and budget safety checks; no network or benchmark scores."""
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from kb import global_rag
from tools.evaluate_global_bonus import RequestAllowance


def main():
    notes = {"alpha": {"facts": ["Export requires load."]}}
    partition = {"communities": [{"id": "c0", "title": "Export", "pages": ["alpha"]}]}
    valid = {"text": "Load before export.", "source": "alpha", "evidence": "Export requires load."}
    bad = dict(valid, source="invented")
    seen = []

    def chat(prompt, system, **kwargs):
        seen.append(system)
        if system == global_rag.REPORT_SYSTEM:
            return json.dumps({"title": "Export", "findings": [valid, bad]})
        return json.dumps({"points": [dict(valid, score=90), dict(bad, score=100),
                                      dict(valid, score="NaN"), dict(valid, evidence="invented", score=100)]})

    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "reports.json"
        with patch.object(global_rag.llm, "chat", side_effect=chat), patch.object(global_rag, "generate", return_value="Load first. [alpha]"):
            index = global_rag.compile_reports(partition, notes, target)
            assert index["complete"] and len(index["communities"][0]["findings"]) == 1
            global_rag.compile_reports(partition, notes, target)
            assert seen.count(global_rag.REPORT_SYSTEM) == 1
            result = global_rag.answer("Export requirements?", index, notes)
            assert result["pages"] == ["alpha"] and len(result["map_trace"][0]["points"]) == 1
            assert result["invalid_map_responses"] == 0
            changed = {"alpha": {"facts": ["Changed source."]}}
            try:
                global_rag.answer("Export?", index, changed)
                raise AssertionError("Stale index accepted")
            except ValueError:
                pass
        with patch.object(global_rag.llm, "chat", return_value="invalid"):
            assert not global_rag.map_report("Export?", index["communities"][0], notes)["valid_response"]
        with patch.object(global_rag.llm, "chat", return_value='{"points": []}'):
            assert global_rag.map_report("Unrelated?", index["communities"][0], notes)["points"] == []
        point = dict(valid, score=90)
        context, pages = global_rag.reduce_context([{"points": [point, point, dict(point, text="x" * 15000)]}])
        assert pages == ["alpha"] and context.count("Supporting note:") == 1
        ledger = Path(folder) / "budget.json"
        try:
            RequestAllowance(ledger, 2)
            raise AssertionError("Missing approval accepted")
        except ValueError:
            pass
        ledger.write_text(json.dumps({"approved_by": "learner", "approval_source": "synthetic test only",
                                     "authorized_additional_requests": 1, "used_requests": 0}))
        allowance = RequestAllowance(ledger, 32)
        def fail():
            raise OSError("simulated provider failure")
        try:
            allowance.wrap(fail)()
        except OSError:
            pass
        assert json.loads(ledger.read_text())["used_requests"] == 1
        try:
            allowance.wrap(lambda: None)()
            raise AssertionError("Request cap bypassed")
        except RuntimeError:
            pass
    print("Global RAG offline integration and request guard: PASS (synthetic only)")


if __name__ == "__main__":
    main()
