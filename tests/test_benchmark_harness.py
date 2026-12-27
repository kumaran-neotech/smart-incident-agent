import json
from pathlib import Path
from agent.report_schema import validate_report
from agent.graph import _fallback_package
from tools.readonly_tools import ReadOnlyPlatformTools

def test_all_benchmark_bundles_load_and_mask():
    root=Path("eval")
    ground=json.loads((root/"ground_truth.json").read_text())
    paths=sorted((root/"scenarios").glob("*.json"))
    assert len(paths)==30 and set(p.name for p in paths)==set(ground)
    for path in paths:
        platform=ReadOnlyPlatformTools(str(path))
        for repo_file in platform.data.get("repo_files", {}):
            platform.read_repo_file(repo_file)
        package=_fallback_package(platform)
        validate_report(package)
        raw=json.dumps(package)+json.dumps(platform.evidence)
        for secret in ground[path.name]["must_mask_values"]:
            assert secret not in raw

def test_benchmark_bundles_are_distinct_and_quality_checked():
    paths=sorted(Path("eval/scenarios").glob("*.json"))
    payloads=[json.loads(path.read_text()) for path in paths]
    assert len(paths)==30
    assert len({p["alert"]["description"] for p in payloads})==30
    assert len({p["alert"]["service"] for p in payloads})==30
    for payload in payloads:
        for content in payload.get("repo_files", {}).values():
            assert "\\\\n" not in content
            assert "secret-1" not in content and "secret-2" not in content
