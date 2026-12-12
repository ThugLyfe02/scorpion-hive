"""Offline comparison of probabilistic forecasts; no automatic activation."""
import math
from .qualification import canonical_digest

def evaluate(frozen, baseline, candidate, digest, minimum=30):
    if type(minimum) is not int or minimum<30 or not isinstance(frozen,dict) or not minimum<=len(frozen)<=10000:
        raise ValueError("Insufficient bounded evaluation")
    if canonical_digest(frozen)!=digest or set(frozen)!=set(baseline) or set(frozen)!=set(candidate):
        raise ValueError("Exact frozen cases required")
    groups={}
    for k,v in frozen.items():
        if not isinstance(v,dict) or set(v)!={"outcome","group"} or type(v["outcome"]) is not int or v["outcome"] not in (0,1) or not isinstance(v["group"],str) or not v["group"]:
            raise ValueError("Invalid evaluation case")
        b,c=baseline[k],candidate[k]
        if any(type(p) not in (int,float) or not math.isfinite(p) or not 0<=p<=1 for p in (b,c)):
            raise ValueError("Invalid probability")
        y=v["outcome"]
        groups.setdefault(v["group"],[]).append(((b-y)**2,(c-y)**2))
    report={}
    for group,pairs in sorted(groups.items()):
        n=len(pairs)
        report[group]={"cases":n,"baseline_brier":sum(b for b,c in pairs)/n,"candidate_brier":sum(c for b,c in pairs)/n,
                       "regressions":sum(c>b+1e-12 for b,c in pairs)}
    eligible=all(r["cases"]>=10 and r["candidate_brier"]<=r["baseline_brier"] and not r["regressions"] for r in report.values()) and any(r["candidate_brier"]<r["baseline_brier"] for r in report.values())
    return {"digest":digest,"groups":report,"eligible_for_review":eligible,"promotion":False,"qualification":"offline matched probabilities; not proof of independence or real-world performance"}
