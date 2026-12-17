"""Failure-informed fixed-policy revision; evaluation never selects the candidate.

The V8 stress cases serve as development data. A distinct authored holdout
and the frozen original grid are only evaluated after selecting one revision.
No empirical generalization, dynamic code, or promotion.
"""
import itertools
from .arena import decide,tournament,cases
from .stress import CASES
from .community.qualification import canonical_digest

HOLDOUT=(
 ("confidence-35",{"spread":1,"depth":80,"age":1,"source":1,"confidence":35},1),
 ("confidence-40",{"spread":1,"depth":80,"age":1,"source":1,"confidence":40},0),
 ("spread-3-depth-75",{"spread":3,"depth":75,"age":1,"source":1,"confidence":80},1),
 ("spread-2-clean",{"spread":2,"depth":75,"age":1,"source":1,"confidence":80},0),
 ("depth-29",{"spread":1,"depth":29,"age":1,"source":1,"confidence":80},1),
 ("depth-31",{"spread":1,"depth":31,"age":1,"source":1,"confidence":80},0),
 ("depth-25",{"spread":2,"depth":25,"age":1,"source":1,"confidence":80},2),
 ("spread-4",{"spread":4,"depth":75,"age":1,"source":1,"confidence":80},2),
 ("missing-source-new",{"spread":2,"depth":80,"age":1,"source":0,"confidence":95},1),
 ("stale-new",{"spread":2,"depth":80,"age":5,"source":1,"confidence":95},1),
 ("compound-new",{"spread":3,"depth":28,"age":2,"source":1,"confidence":30},1),
 ("extreme-compound",{"spread":9,"depth":7,"age":8,"source":0,"confidence":15},2),
 ("clean-boundary",{"spread":2,"depth":31,"age":2,"source":1,"confidence":40},0),
 ("confidence-0",{"spread":1,"depth":80,"age":0,"source":1,"confidence":0},1),
 ("depth-30",{"spread":1,"depth":30,"age":2,"source":1,"confidence":80},1),
 ("wide-depth-clean",{"spread":2,"depth":110,"age":1,"source":1,"confidence":95},0),
)

def revised(base,overlay,x):
    original=decide(base,x)
    if original!=0:return original
    confidence,spread,depth=overlay
    if x["confidence"]<confidence or (spread and x["spread"]>=spread) or (depth and x["depth"]<=depth):
        return 1
    return 0

def evaluate(base,overlay,rows):
    failures=[]
    for name,x,y in rows:
        p=revised(base,overlay,x)
        if p!=y:failures.append({"case":name,"expected":y,"observed":p,
            "severity":"critical" if p==0 and y!=0 else "mismatch"})
    return {"cases":len(rows),"correct":len(rows)-len(failures),
        "critical":sum(f["severity"]=="critical" for f in failures),"failures":failures}

def revision_report():
    arena=tournament()
    base=arena["candidate_policy"]
    baseline=(0,0,0)
    candidates=list(itertools.product((0,40,60),(0,3,2),(0,30,40)))
    dev=[(p,evaluate(base,p,CASES)) for p in candidates]
    # Select only on development failures, then minimize changed rule parameters.
    chosen,training=min(dev,key=lambda x:(x[1]["critical"],len(x[1]["failures"]),sum(v!=0 for v in x[0]),x[0]))
    old=evaluate(base,baseline,HOLDOUT);new=evaluate(base,chosen,HOLDOUT)
    regression=sum(revised(base,baseline,x)==y and revised(base,chosen,x)!=y
                   for _,x,y in HOLDOUT)
    original=cases("development")+cases("evaluation")
    original_regression=sum(decide(base,x)==y and revised(base,chosen,x)!=y for x,y in original)
    eligible=(new["critical"]==0 and new["correct"]>old["correct"] and regression==0 and original_regression==0)
    return {"suite":"failure-revision-v1","source_policy":base,"overlay":chosen,
        "development_digest":canonical_digest(CASES),"evaluation_digest":canonical_digest(HOLDOUT),
        "candidates":len(candidates),"development":training,"baseline":old,"candidate":new,
        "holdout_regressions":regression,"original_grid_regressions":original_regression,
        "original_grid_cases":len(original),"eligible_for_review":eligible,"promotion":False,
        "qualification":"failure-informed authored policy revision; no real model or market generalization"}
