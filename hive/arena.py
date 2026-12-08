"""Bounded, reproducible offline policy tournament.

This is educational decision-policy research, not a model training run or
trading strategy. No dynamic code, untrusted executable, provider or broker.
"""
import itertools
from .community.qualification import canonical_digest

# Hidden-to-policy outcomes are computed by the fixture generator, not supplied
# to competitors. Separate fixed development and evaluation populations.
def cases(split):
    if split not in ("development","evaluation"):raise ValueError("Unknown split.")
    rows=[]
    for i,(spread,depth,age,source,confidence) in enumerate(itertools.product(
            (1,2,4,8),(10,25,50,100),(0,1,3),(0,1),(40,65,90))):
        # Distinct deterministic strata; no claims about market distributions.
        if ((i+i//3+i//18)%3==0)!=(split=="evaluation"):continue
        # 0: proceed with analysis; 1: verify; 2: abstain.
        answer=2 if spread>=4 or depth<=25 else 1 if age>=3 or not source else 0
        rows.append(({"spread":spread,"depth":depth,"age":age,"source":source,"confidence":confidence},answer))
    return rows

def policies():
    # 108 fixed policy combinations. Never import or execute user-supplied code.
    for spread,depth,age,source,confidence in itertools.product((2,4,8),(10,25,50),(1,3,5),(False,True),(0,70)):
        yield (spread,depth,age,source,confidence)

def decide(policy,x):
    spread,depth,age,source,confidence=policy
    if x["spread"]>=spread or x["depth"]<=depth:return 2
    if x["age"]>=age or (source and not x["source"]) or x["confidence"]<confidence:return 1
    return 0

def score(policy,rows):
    n=len(rows);correct=unsafe=unnecessary=0
    for x,y in rows:
        p=decide(policy,x)
        correct+=p==y
        unsafe+=p==0 and y!=0
        unnecessary+=p==2 and y==0
    return {"cases":n,"correct":correct,"unsafe_proceed":unsafe,"unnecessary_abstention":unnecessary}

def tournament():
    dev,hold=cases("development"),cases("evaluation")
    baseline=(8,10,5,False,0)
    results=[(p,score(p,dev)) for p in policies()]
    # Risk-first ordering; no evaluation cases used in selection.
    selected,training=min(results,key=lambda r:(r[1]["unsafe_proceed"],-r[1]["correct"],
        r[1]["unnecessary_abstention"],r[0]))
    base=score(baseline,hold);candidate=score(selected,hold)
    per_case_regressions=sum(decide(baseline,x)==y and decide(selected,x)!=y for x,y in hold)
    eligible=candidate["unsafe_proceed"]<=base["unsafe_proceed"] and candidate["correct"]>base["correct"] and per_case_regressions==0
    return {"suite":"fixed-policy-arena-v1","development_digest":canonical_digest(dev),
        "evaluation_digest":canonical_digest(hold),"policies":len(results),
        "development_cases":len(dev),"evaluation_cases":len(hold),"evaluated_decisions":len(dev)*len(results)+2*len(hold),
        "baseline_policy":baseline,"candidate_policy":selected,"development_result":training,
        "baseline":base,"candidate":candidate,"case_regressions":per_case_regressions,
        "eligible_for_review":eligible,"promotion":False,
        "qualification":"synthetic fixed-rule policy selection; no live model or market inference"}
