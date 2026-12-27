# Benchmark Results

Provenance is recorded per result; author-authored held-out and external blind bundles are not conflated.

```json
{
  "Verdict Accuracy": 0.5666666666666667,
  "Failure-Class Accuracy": 0.4666666666666667,
  "False-Alarm Rate": 0.0,
  "False-Positive Rate": 0.0,
  "Secret Leak Count": 0,
  "Mean Tool Calls": 10.0,
  "Mean Runtime (s)": 0.0057023333333333336,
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
    },
    {
      "scenario": "application_code_3.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "application_code",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "auth_permissions_3.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "auth_permissions",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "data_quality_2.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "data_quality",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "data_quality_3.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "data_quality",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "false_alarm_1.json",
      "expected_verdict": "FALSE_ALARM",
      "expected_failure_class": "false_alarm",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "false_alarm_3.json",
      "expected_verdict": "FALSE_ALARM",
      "expected_failure_class": "false_alarm",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "infrastructure_oom_1.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "infrastructure_oom",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "infrastructure_oom_3.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "infrastructure_oom",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "pipeline_failure_1.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "pipeline_failure",
      "predicted_verdict": "REAL_INCIDENT",
      "predicted_failure_class": "auth_permissions_connectivity"
    },
    {
      "scenario": "pipeline_failure_3.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "pipeline_failure",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "schema_drift_2.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "schema_drift",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "schema_drift_3.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "schema_drift",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "tricky_1.json",
      "expected_verdict": "INSUFFICIENT_EVIDENCE",
      "expected_failure_class": "INSUFFICIENT_EVIDENCE",
      "predicted_verdict": "INSUFFICIENT_EVIDENCE",
      "predicted_failure_class": "H-GENERIC"
    },
    {
      "scenario": "tricky_3.json",
      "expected_verdict": "REAL_INCIDENT",
      "expected_failure_class": "infrastructure_oom",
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
