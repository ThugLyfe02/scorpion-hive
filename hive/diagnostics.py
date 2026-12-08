"""Deterministic synthetic educational checks, not a market or model benchmark."""
import time
from .community.qualification import canonical_digest,validate_replay,compare_candidates

def drawdown_recovery(loss_bps):
    if type(loss_bps) is not int or not 0<=loss_bps<10000:raise ValueError("Invalid loss.")
    # Exact integer fraction avoids binary rounding near 100% loss.
    return loss_bps,10000-loss_bps

def run_contracts():
    start=time.perf_counter()
    checks={}
    # Exhaustive integer-basis-point arithmetic identity; no market data.
    checks["drawdown_identity"]=sum(1 for loss in range(10000)
        if (lambda n,d: (10000-loss)*(d+n)==10000*d)(*drawdown_recovery(loss)))
    manifest={"source":"synthetic-fixture","license_ref":"internal-test","version":"1","time_basis":"utc_unix_seconds"}
    accepted=0; rejected=0
    for i in range(128):
        row={"event_id":str(i),"event_at":i,"available_at":i+1,"decision_at":i+2,"facts":{}}
        records=[row]
        validate_replay(manifest,records,canonical_digest({"manifest":manifest,"records":records}))
        accepted+=1
        bad=[{**row,"decision_at":i}]
        try:validate_replay(manifest,bad,canonical_digest({"manifest":manifest,"records":bad}))
        except ValueError:rejected+=1
    checks["valid_temporal_cases"]=accepted
    checks["future_leakage_rejected"]=rejected
    frozen={str(i):i%3 for i in range(120)}
    baseline=dict(frozen);baseline["0"]=1
    candidate=dict(frozen);candidate["1"]=2
    q=compare_candidates(frozen,baseline,candidate,canonical_digest(frozen))
    checks["regression_blocks_candidate"]=int(not q["eligible_for_review"] and q["regressions"]==1)
    expected={"drawdown_identity":10000,"valid_temporal_cases":128,"future_leakage_rejected":128,"regression_blocks_candidate":1}
    return {"suite":"contracts-v1","fixture_digest":canonical_digest(expected),"checks":checks,
        "passed":checks==expected,"elapsed_ms":round((time.perf_counter()-start)*1000,3),
        "qualification":"synthetic software contracts only; no external inference or trading"}
