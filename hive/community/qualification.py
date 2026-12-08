"""Small, explicit research contracts; no strategy engine or automatic promotion."""
import hashlib
import json
import math

def canonical_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def validate_replay(manifest,records,expected_digest):
    """Validate an upstream export, not market authenticity or data entitlement."""
    if not isinstance(manifest,dict) or set(manifest)!={"source","license_ref","version","time_basis"}:
        raise ValueError("Source, license reference, version and time basis are required.")
    if not all(isinstance(v,str) and 1<=len(v)<=300 for v in manifest.values()) or manifest["time_basis"]!="utc_unix_seconds":
        raise ValueError("Invalid manifest.")
    if not isinstance(records,list) or not 1<=len(records)<=10000:
        raise ValueError("Expected bounded upstream replay export.")
    prior=None
    for r in records:
        if not isinstance(r,dict) or set(r)!={"event_id","event_at","available_at","decision_at","facts"}:
            raise ValueError("Invalid replay record.")
        if not isinstance(r["event_id"],str) or not r["event_id"] or not isinstance(r["facts"],dict):
            raise ValueError("Invalid replay data.")
        t=[r[k] for k in ("event_at","available_at","decision_at")]
        if any(type(v) not in (float,int) or not math.isfinite(v) for v in t) or not t[0]<=t[1]<=t[2]:
            raise ValueError("Information was not available at the simulated decision.")
        if prior is not None and t[2]<prior:raise ValueError("Decision clock regressed.")
        prior=t[2]
    if len({r["event_id"] for r in records})!=len(records):raise ValueError("Duplicate event identity.")
    actual=canonical_digest({"manifest":manifest,"records":records})
    if actual!=expected_digest:raise ValueError("Replay artifact digest mismatch.")
    return {"digest":actual,"records":len(records),"source":manifest["source"],"qualification":"temporal-contract-only"}

def compare_candidates(frozen,baseline,candidate,expected_digest,min_cases=10):
    """Matched correctness comparison; a recommendation, never an activation grant."""
    if type(min_cases) is not int or min_cases<10:raise ValueError("Minimum ten matched cases required.")
    if not isinstance(frozen,dict) or len(frozen)<min_cases or not all(isinstance(k,str) and type(v)is int and v in (0,1,2) for k,v in frozen.items()):
        raise ValueError("Invalid or insufficient frozen evaluation.")
    if canonical_digest(frozen)!=expected_digest:raise ValueError("Evaluation digest mismatch.")
    if set(baseline)!=set(frozen) or set(candidate)!=set(frozen):raise ValueError("Exact matched cases required.")
    if any(type(x)is not int or x not in (0,1,2) for mapping in (baseline,candidate) for x in mapping.values()):
        raise ValueError("Invalid answers.")
    wins=sum(baseline[k]!=v and candidate[k]==v for k,v in frozen.items())
    losses=sum(baseline[k]==v and candidate[k]!=v for k,v in frozen.items())
    return {"cases":len(frozen),"baseline_correct":sum(baseline[k]==v for k,v in frozen.items()),
            "candidate_correct":sum(candidate[k]==v for k,v in frozen.items()),"wins":wins,"regressions":losses,
            "eligible_for_review":wins>0 and losses==0,"promotion":False,
            "qualification":"matched educational answers only; independent cost, safety and robustness review required"}
