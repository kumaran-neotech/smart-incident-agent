import json
from pathlib import Path
import pytest

@pytest.mark.committed_outputs
def test_committed_traces_are_live_gemini_outputs():
    traces = sorted(Path("outputs").glob("*_trace.json"))
    assert traces
    for path in traces:
        trace = json.loads(path.read_text(encoding="utf-8"))
        assert trace.get("fallback_used") is False
        assert trace.get("model") != "python-evidence-fallback"
