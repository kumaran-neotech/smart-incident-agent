import argparse, json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agent.graph import _fallback_package, run_investigation
from tools.readonly_tools import ReadOnlyPlatformTools

CLASS_ALIASES = {
    "schema_or_contract_change": "schema_drift",
    "auth_permissions_connectivity": "auth_permissions",
    "api_rate_limit_or_dependency": "api_rate_limit",
    "scheduled_or_false_alarm": "false_alarm",
    "FALSE_ALARM": "false_alarm",
}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["fallback","gemini","both"], default="fallback")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--delay", type=float, default=0)
    parser.add_argument("--only", default="")
    parser.add_argument("--external-dir", default="eval/blind")
    args=parser.parse_args()
    paths=sorted(Path("eval/scenarios").glob("*.json"))
    paths += sorted(Path(args.external_dir).glob("*.json"))
    paths=[p for p in paths if args.only in p.name][:args.limit]
    out=Path("eval/results"); out.mkdir(parents=True, exist_ok=True)
    ground=json.loads((ROOT/"eval"/"ground_truth.json").read_text())
    results=[]
    for path in paths:
        started=time.perf_counter()
        if args.mode == "fallback":
            platform=ReadOnlyPlatformTools(str(path)); [platform.read_repo_file(f) for f in platform.data.get("repo_files", {})]; package=_fallback_package(platform); trace={"model":"python-evidence-fallback","fallback_used":True,"token_usage":{"total_tokens":None},"evidence":platform.evidence,"total_tool_calls":len(platform.evidence)}
        else:
            package, trace = run_investigation(str(path), seed=0)
        serialized=json.dumps({"package":package,"trace":trace,"evidence":trace.get("evidence",[])},default=str)
        result={"scenario":path.name,"provenance":"external blind" if path.parent.name == "blind" else "author-authored synthetic","verdict":package.get("verdict"),"failure_class":next((h.get("hypothesis_id") for h in package.get("hypotheses_tested",[]) if h.get("status")=="CONFIRMED"),"H-GENERIC"),"runtime_seconds":round(time.perf_counter()-started,6),"tool_calls":trace.get("total_tool_calls",len(trace.get("evidence",[]))),"tokens":trace.get("token_usage",{}).get("total_tokens"),"model":trace.get("model"),"attempted_model":trace.get("attempted_model"),"fallback_used":trace.get("fallback_used"),"error":str(trace.get("error", ""))[:300],"secret_leaks":[secret for secret in ground.get(path.name,{}).get("must_mask_values",[]) if secret in serialized]}
        (out/f"{path.stem}.json").write_text(json.dumps({"package":package,"result":result},indent=2),encoding="utf-8")
        results.append(result)
        if args.delay: time.sleep(args.delay)
    scored=[r for r in results if r["scenario"] in ground]
    verdict_accuracy=sum(r["verdict"]==ground[r["scenario"]]["verdict"] for r in scored)/len(scored) if scored else 0
    class_accuracy=sum(CLASS_ALIASES.get(r["failure_class"], r["failure_class"])==ground[r["scenario"]]["failure_class"] for r in scored)/len(scored) if scored else 0
    real=[r for r in scored if ground[r["scenario"]]["verdict"]=="REAL_INCIDENT"]
    false=[r for r in scored if ground[r["scenario"]]["verdict"]=="FALSE_ALARM"]
    leaks=[r["scenario"] for r in scored if r.get("secret_leaks")]
    for row in scored:
        row["expected_verdict"] = ground[row["scenario"]]["verdict"]
        row["expected_failure_class"] = ground[row["scenario"]]["failure_class"]
        row["predicted_verdict"] = row["verdict"]
        row["predicted_failure_class"] = row["failure_class"]
    misclassifications=[]
    for row in scored:
        predicted_class=CLASS_ALIASES.get(row["predicted_failure_class"], row["predicted_failure_class"])
        if row["predicted_verdict"] != row["expected_verdict"] or predicted_class != row["expected_failure_class"]:
            misclassifications.append({k:row[k] for k in ["scenario","expected_verdict","expected_failure_class","predicted_verdict","predicted_failure_class"]})
    summary={"Verdict Accuracy":verdict_accuracy,"Failure-Class Accuracy":class_accuracy,"False-Alarm Rate":sum(r["verdict"]=="FALSE_ALARM" for r in real)/len(real) if real else 0,"False-Positive Rate":sum(r["verdict"]=="REAL_INCIDENT" for r in false)/len(false) if false else 0,"Secret Leak Count":len(leaks),"Mean Tool Calls":sum(r["tool_calls"] for r in results)/len(results) if results else 0,"Mean Runtime (s)":sum(r["runtime_seconds"] for r in results)/len(results) if results else 0,"Mean Tokens":None,"misclassifications":misclassifications,"tricky_labels":{name:ground[name] for name in sorted(ground) if name.startswith("tricky_")}}
    if args.limit is None and not args.only:
        (ROOT/"docs"/"BENCHMARK_RESULTS.md").write_text("# Benchmark Results\n\nThese are author-authored synthetic scenarios. External blind scenarios are reported separately when supplied.\n\n```json\n"+json.dumps(summary,indent=2)+"\n```\n\nEvery misclassification is listed; no weak result is hidden.\n",encoding="utf-8")
    print(json.dumps({"scenarios":len(results),"summary":summary,"results":results},indent=2))
if __name__ == "__main__": main()
