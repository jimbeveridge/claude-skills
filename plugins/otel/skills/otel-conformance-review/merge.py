# Copyright (c) 2026 James E Beveridge. MIT License; see LICENSE.
"""Merge a Workflow result into one readable text file.

Usage: python3 -I merge.py <workflow-output.json> > merged.txt
Accepts either the raw result array or the task output object {"result": [...]}.
"""
import json
import sys

data = json.load(open(sys.argv[1]))
if isinstance(data, dict):
    data = data.get("result", [])

for a in data:
    review = a.get("review") or {}
    verify = a.get("verify") or {}
    verdicts = {v["id"]: v for v in verify.get("verdicts") or []}
    print(f"\n######## {a['area']}: {a.get('title', '')}")
    for f in review.get("findings", []):
        v = verdicts.get(f["id"], {})
        print(f"\n## {f['id']} [{f['severity']}/{f['classification']}] -> {v.get('verdict')} {v.get('correctedSeverity', '')}")
        print(f["title"])
        print(f"DOC: {f['docUrl']} | {f.get('docLevelAndStability', '')}")
        print(f"QUOTE: {f['docQuote']}")
        print(f"CODE: {', '.join(f['codeRefs'])}")
        print(f"NOW: {f['currentBehavior']}")
        print(f"FIX: {f['recommendedChange']}")
        print(f"CHECKER: {v.get('reason', '(no verdict)')}")
        if v.get("correctedRecommendation"):
            print(f"CHECKER FIX: {v['correctedRecommendation']}")
    print("\nCONFORMING:", *review.get("conforming", []), sep="\n- ")
    print("\nMISSED (checker):", *verify.get("missedIssues", []), sep="\n- ")
    if review.get("proposedRuleText"):
        print("\nPROPOSED RULE:\n" + review["proposedRuleText"])
    if verify.get("ruleTextCritique"):
        print("\nRULE CRITIQUE:\n" + verify["ruleTextCritique"])
