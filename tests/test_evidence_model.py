from agent.evidence_model import normalize_evidence


TOOLS = [
    ("get_alert_context", "DIRECT"),
    ("query_logs", "DIRECT"),
    ("get_pipeline_config", "SUPPORTING"),
    ("get_git_diff", "SUPPORTING"),
    ("get_lineage", "SUPPORTING"),
    ("search_past_incidents", "HISTORICAL"),
]


def test_all_six_tools_are_normalized_and_classified():
    raw = [{"tool_call_id": f"TC-{i:03d}", "tool": tool, "arguments": {}, "data": {}}
           for i, (tool, _) in enumerate(TOOLS, 1)]
    records = normalize_evidence(raw)
    assert [(record.tool, record.evidence_class) for record in records] == TOOLS


def test_tool_call_ids_are_preserved_exactly():
    records = normalize_evidence([{"tool_call_id": "TC-042", "tool": "query_logs", "data": {}}])
    assert records[0].evidence_id == "TC-042"


def test_timestamp_is_preserved_only_when_present():
    records = normalize_evidence([
        {"tool_call_id": "TC-001", "tool": "get_alert_context", "timestamp": "2026-12-25T00:00:00Z", "data": {}},
        {"tool_call_id": "TC-002", "tool": "query_logs", "data": {"ts": "2026-12-25T00:01:00Z"}},
        {"tool_call_id": "TC-003", "tool": "query_logs", "data": {"message": "no timestamp"}},
    ])
    assert [record.timestamp for record in records] == ["2026-12-25T00:00:00Z", "2026-12-25T00:01:00Z", None]


def test_malformed_entries_and_missing_ids_are_skipped():
    records = normalize_evidence([
        None,
        {},
        {"tool": "query_logs", "data": {}},
        {"tool_call_id": "", "tool": "query_logs", "data": {}},
        {"tool_call_id": "TC-001", "data": {}},
        {"tool_call_id": "TC-002", "tool": "query_logs", "data": {"ok": True}},
    ])
    assert [record.evidence_id for record in records] == ["TC-002"]


def test_nested_content_and_arguments_are_preserved_and_masked():
    records = normalize_evidence([{
        "tool_call_id": "TC-001",
        "tool": "query_logs",
        "arguments": {"filters": [{"token": "Bearer abcdefghij123"}]},
        "data": {"items": [{"message": "api_key=sk_live_1234567890"}, {"nested": {"email": "user@example.com"}}]},
    }])
    record = records[0]
    assert record.content["items"][0]["message"] == "api_key=[REDACTED]"
    assert "example.com" not in record.content["items"][1]["nested"]["email"]
    assert "abcdef" not in record.arguments["filters"][0]["token"]


def test_empty_or_none_evidence_returns_empty_list():
    assert normalize_evidence([]) == []
    assert normalize_evidence(None) == []
