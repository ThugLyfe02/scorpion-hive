"""Independent reference checks for generated educational puzzle families.

Reference answers are reconstructed from the *displayed* prompts and clues,
without accessing generator seed bytes, answer normalization or generator math.
The finite deterministic sample is regression evidence, not a proof of all inputs.
"""
import json
import re
from fractions import Fraction
from .community.odyssey import LABS,variant
from .community.signal_relay import relay_payload
from .community.qualification import canonical_digest

def numbers(text):
    return tuple(map(int,re.findall(r"\d+",text)))

def first_common(intervals):
    # Brute-force reference, intentionally independent of math.lcm.
    for second in range(1,5000):
        if all(second%x==0 for x in intervals):return str(second)
    raise ValueError("Reference interval exceeds fixture bound.")

def reference(kind,p):
    n=numbers(p["prompt"])
    if kind=="bayes":
        true,false=n
        return str(Fraction(true,true+false))
    if kind=="cycles":
        return first_common(n[:3])
    if kind=="recovery":
        original,lost=n
        return str(Fraction(lost,original-lost))
    if kind=="dependency":
        findings,descendants,_=n
        # Explicitly construct unique node identities rather than using the formula.
        nodes={"source"}|{("finding",i) for i in range(findings)}|{("report",i,j) for i in range(findings) for j in range(descendants)}
        return str(len(nodes))
    if kind=="consensus":
        return str(len(set(re.findall(r"source ([A-Z])",p["prompt"]))))
    slots,occupied,reserved=n
    return str(len([i for i in range(slots) if i>=occupied+reserved]))

def relay_reference(stage,p):
    n=numbers(" ".join(p["clues"]))
    if stage==0:return str(Fraction(n[0],n[0]+n[1]))
    if stage==1:return first_common(n)
    findings,descendants,_=n
    nodes={"source"}|{("finding",i) for i in range(findings)}|{("report",i,j) for i in range(findings) for j in range(descendants)}
    return str(len(nodes))

def qualify(samples=512):
    if type(samples) is not int or not 1<=samples<=1024:raise ValueError("Bounded qualification sample required.")
    results={kind:{"cases":0,"correct":0,"prompts":set()} for kind in LABS+tuple(f"relay-{n}" for n in range(3))}
    examples=[];failed=[]
    for index in range(samples):
        seed=f"independent-fixture-v1:{index}"
        for kind in results:
            if kind.startswith("relay-"):
                stage=int(kind[-1]);p=relay_payload(seed,stage);expected=relay_reference(stage,p)
                prompt=p["prompt"]+" "+" ".join(p["clues"])
                replay=relay_payload(seed,stage)
            else:
                p=variant(seed,kind);expected=reference(kind,p);prompt=p["prompt"];replay=variant(seed,kind)
            r=results[kind];r["cases"]+=1;r["prompts"].add(prompt)
            # Fraction may be an integer if the mathematically correct denominator is 1.
            actual=str(Fraction(p["answer"])) if p["format"]=="fraction" else p["answer"]
            if actual==expected and p==replay:r["correct"]+=1
            elif len(failed)<20:failed.append({"kind":kind,"sample":index,"expected":expected,"actual":actual})
            if index<2:examples.append({"kind":kind,"sample":index,"prompt":prompt,"expected":expected})
    rows=[{"family":k,"cases":v["cases"],"correct":v["correct"],"distinct_prompts":len(v["prompts"])} for k,v in results.items()]
    return {"suite":"independent-puzzle-reference-v1","samples_per_family":samples,
        "families":rows,"total":sum(r["cases"] for r in rows),"correct":sum(r["correct"] for r in rows),
        "fixture_digest":canonical_digest(examples),"failures":failed,
        "passed":all(r["correct"]==r["cases"] for r in rows),
        "qualification":"Finite authored arithmetic and reproducibility sample; not a real-world model benchmark."}

if __name__=="__main__":
    report=qualify()
    print(json.dumps(report,indent=2,sort_keys=True))
    if not report["passed"]:raise SystemExit(1)
