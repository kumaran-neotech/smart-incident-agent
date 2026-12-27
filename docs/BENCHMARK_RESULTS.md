# Benchmark Results

These are author-authored synthetic scenarios, not held-out claims. Fallback and live Gemini results are kept separate; `eval/blind/` is awaiting external teammate bundles.

```json
{
  "Verdict Accuracy": 0.8,
  "Failure-Class Accuracy": 0.6,
  "False-Alarm Rate": 0.0,
  "False-Positive Rate": 0,
  "Secret Leak Count": 0,
  "Mean Tool Calls": 10.0,
  "Mean Runtime (s)": 0.008007,
  "Mean Tokens": null,
  "misclassifications": [
    {
      "scenario": "api_rate_limit_3.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "api_rate_limit",
      "predicted_verdict": "REAL_INCIDENT",
      "predicted_failure_class": "auth_permissions_connectivity"
    },
    {
      "scenario": "application_code_2.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "application_code",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    }
  ],
  "tricky_labels": {
    "tricky_1.json": {
      "verdict": "INSUFFICIENT_EVIDENCE",
      "failure_class": "INSUFFICIENT_EVIDENCE",
      "must_mask_values": [
        "sk_live_fake_tricky1XYZ"
      ]
    },
    "tricky_2.json": {
      "verdict": "REAL_INCIDENT",
      "failure_class": "api_rate_limit",
      "must_mask_values": [
        "sk_live_fake_tricky2XYZ",
        "bearer_fake_token_2026",
        "relay:pw_fake",
        "ops@example.test",
        "+1-555-010-2040"
      ]
    },
    "tricky_3.json": {
      "verdict": "REAL_INCIDENT",
      "failure_class": "infrastructure_oom",
      "must_mask_values": [
        "sk_live_fake_tricky3XYZ"
      ]
    }
  }
}
```

Every misclassification is listed above; no weak result is hidden.
