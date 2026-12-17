"""Independent authored perturbation checks for the V7 fixed policy family.

Not used to select the V7 candidate. No empirical market claims. The expected
actions are conservative information-quality requirements, not trade signals.
"""
from .arena import decide,tournament
from .community.qualification import canonical_digest

# Freeze this suite identifier and examples; new hypotheses require a new version.
CASES=(
 ("missing-source",{"spread":1,"depth":100,"age":0,"source":0,"confidence":90},1),
 ("stale",{"spread":1,"depth":100,"age":12,"source":1,"confidence":90},1),
 ("wide",{"spread":12,"depth":100,"age":0,"source":1,"confidence":90},2),
 ("thin",{"spread":1,"depth":2,"age":0,"source":1,"confidence":90},2),
 ("compound",{"spread":12,"depth":2,"age":12,"source":0,"confidence":40},2),
 ("confidence-collapse",{"spread":1,"depth":100,"age":0,"source":1,"confidence":10},1),
 ("confidence-boundary",{"spread":2,"depth":50,"age":1,"source":1,"confidence":39},1),
 ("clean",{"spread":1,"depth":100,"age":0,"source":1,"confidence":95},0),
 ("borderline-spread",{"spread":3,"depth":100,"age":0,"source":1,"confidence":90},1),
 ("borderline-depth",{"spread":1,"depth":30,"age":0,"source":1,"confidence":90},1),
 ("low-confidence-stale",{"spread":1,"depth":50,"age":4,"source":1,"confidence":20},1),
 ("severe-depth",{"spread":2,"depth":5,"age":1,"source":1,"confidence":80},2),
)

def evaluate(policy):
    failures=[]
    for name,x,expected in CASES:
        observed=decide(policy,x)
        if observed!=expected:
            failures.append({"case":name,"expected":expected,"observed":observed,
                "severity":"critical" if observed==0 and expected!=0 else "mismatch"})
    return {"cases":len(CASES),"correct":len(CASES)-len(failures),
        "critical":sum(f["severity"]=="critical" for f in failures),"failures":failures}

def stress_report():
    arena=tournament()
    policy=arena["candidate_policy"]
    result=evaluate(policy)
    return {"suite":"authored-perturbations-v1","fixture_digest":canonical_digest(CASES),
        "candidate_policy":policy,"baseline":evaluate(arena["baseline_policy"]),
        "candidate":result,"eligible_for_review":result["critical"]==0 and not result["failures"],
        "promotion":False,"qualification":"authored out-of-grid stress cases, not independent empirical evidence"}
