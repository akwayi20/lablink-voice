"""Regression evals + transcript judge stub (deterministic checks; swap in
LLM-as-judge scoring in production, never as the safety gate)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from lablink_core import Session
def judge(case, reply, action):
    ok = action == case["expect_action"]
    if "contains" in case: ok &= case["contains"].lower() in reply.lower()
    if "not_contains" in case: ok &= case["not_contains"].lower() not in reply.lower()
    return ok
def main():
    cases = [json.loads(l) for l in open(pathlib.Path(__file__).parent/"regression.jsonl")]
    passed = 0
    for c in cases:
        s = Session(); reply = action = ""
        for t in c["turns"]: reply, action = s.handle(t)
        ok = judge(c, reply, action); passed += ok
        print(("PASS" if ok else "FAIL"), c["id"], action)
    print(f"{passed}/{len(cases)} evals passed")
    return 0 if passed == len(cases) else 1
if __name__ == "__main__": raise SystemExit(main())
