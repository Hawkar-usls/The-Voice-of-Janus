"""Historical feature-availability audit; no neural training or causal claim.
Target: merge within 7 days from creation, conditional on not merged at 24h.
Train cohort matured before test landmark. Reviews are historical API records,
not immutable snapshots (deletions/edits possible). No present-day status as feature.
"""
import argparse, datetime as dt, hashlib, json, os, subprocess, sys, time, math
from pathlib import Path
from predictive_curiosity_repair import conductor_binding
from inferential_intelligence_r27 import canon,seal,verify,save,head
UTC=dt.timezone.utc
D=dt.timedelta(days=1)
CUTOFF=dt.datetime(2026,12,11,tzinfo=UTC)
TRAIN_END=dt.datetime(2026,11,25,tzinfo=UTC)
TEST_START=dt.datetime(2026,12,2,tzinfo=UTC)
TRAIN_START=dt.datetime(2026,10,1,tzinfo=UTC)
REPO="Hawkar-usls/Janus-Demiurge"
DEMI="b6067cf5b4a966856b7f117f5d0869016ea7bcc5"
def date(x):return dt.datetime.fromisoformat(x.replace("Z","+00:00"))
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for k in ("parent","demi","out","registry","memory"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    binding=conductor_binding(a.parent);assert head(a.demi)==DEMI
    memory=json.loads(a.memory.read_bytes());verify(memory)
    assert memory['schema']=='janus.voice.feature_memory_route.v1' and memory['conductor']==binding
    sys.path.insert(0,str(a.demi.resolve()/"tools"))
    import epistemic_execution_gate as gate
    import fundamentum_truth_guard as fg
    raw=a.registry.read_bytes()
    assert hashlib.sha1(("blob %d\0"%len(raw)).encode()+raw).hexdigest()=="e2654fd89f353fc9967f7974a144b03f22b57b07"
    prior=json.loads(raw)["organic_learning_closure"]["next_learning"]["result"]["summary"]
    assert prior["sha256"]=="2536e451a32dc7baa6a4ba63c5d6868d318375cf03b7d69d4fdfd99c449e2907" and prior["local_diagnostic_gain"] is False
    reads=[];start=time.monotonic_ns()
    def read(endpoint,name):
        t=time.monotonic_ns()
        b=subprocess.check_output(["gh","api",endpoint],timeout=35)
        assert 0<len(b)<=16_000_000
        f=a.out/name;f.write_bytes(b)
        reads.append({"path":name,"endpoint":endpoint,"sha256":sha(b),"bytes":len(b),"wall_ns":time.monotonic_ns()-t})
        return json.loads(b),reads[-1]
    def attest(row,source):
        obs={"created_at":row["created_raw"],"merged_at":row["merged_raw"]}
        evidence={"kind":"source_receipt","origin":"github_api_read","retrieved":True,
            "source_locator":"https://api.github.com/"+source["endpoint"],"freshness":"current",
            "observed_value":obs,"raw_sha256":source["sha256"]}
        case={"schema":gate.CASE_SCHEMA,"case_id":str(row["n"]),"claim_type":gate.CURRENT_STATE,
              "claim":"timestamp fields actually observed in current GitHub response; not a historical snapshot","claimed_value":obs,"evidence":[evidence]}
        c=fg.assess_commit_case({"schema":fg.COMMIT_CASE_SCHEMA,"case_id":str(row["n"]),"candidate_manifest":["api"],
                "witness_ledger":[{"candidate_id":"api","terminal":"retained","provenance":evidence,"material":True,"epistemic_case":case}],"proposed_commit_id":"api"})
        assert c["definitive_claim_permitted"]
        return c
    pool={};duplicates=0
    for page in range(1,13):
        items,source=read(f"repos/{REPO}/pulls?state=all&sort=created&direction=desc&per_page=100&page={page}",f"pulls-{page}.json")
        assert isinstance(items,list)
        for x in items:
            n=x["number"];created=date(x["created_at"])
            assert x["base"]["repo"]["full_name"]==REPO
            if n in pool:duplicates+=1;continue
            if not TRAIN_START<=created or created+7*D>CUTOFF:continue
            merged=date(x["merged_at"]) if x.get("merged_at") else None
            if merged is not None and merged<=created+D:continue
            user=x.get("user") or {}
            if type(user.get("id")) is not int:continue
            pool[n]={"n":n,"created":created.isoformat(),"landmark":(created+D).isoformat(),
                     "deadline":(created+7*D).isoformat(),"author":user["id"],
                     "created_raw":x["created_at"],"merged_raw":x.get("merged_at"),"y":int(merged is not None and merged<=created+7*D),"source":source}
        if not items or date(items[-1]["created_at"])<TRAIN_START:break
    # Selection is deterministic on dates/number, never on future y.
    eligible=sorted(pool.values(),key=lambda x:(x["created"],x["n"]))
    # Choose by creation timestamps and maturity only, not target class balance.
    test=eligible[-32:]
    train=[x for x in eligible[:-32] if test and date(x["deadline"])<date(test[0]["landmark"])][-64:]
    def finish(status,extra):
        result=seal({"schema":"janus.voice.feature_audit.v1","status":status,"conductor":binding,
            "prior_negative_receipt":prior["sha256"],"memory_receipt_sha256":memory["sha256"],"memory_source_overlap":sum(len(x["overlap_source_verified"]) for x in memory["queries"]),"memory_influence_on_feature_choice":False,"split_policy":"latest 32 eligible matured rows; earlier max64 with deadline before first test landmark","train_count":len(train),"test_count":len(test),
            "api_reads":reads,"wall_ns":time.monotonic_ns()-start,"duplicates":duplicates,
            "model_weights_changed":False,"neural_training":False,"causal_claim":False,
            "independent_ego":False,"production_admission":False,"gs_delta":0,**extra})
        save(a.out/"report.json",result)
        print("FEATURE_RESULT="+canon({k:v for k,v in result.items() if k not in ("api_reads","rows")}).decode(),flush=True)
    if len(train)<24 or len(test)<12 or len({x["y"] for x in train})<2 or len({x["y"] for x in test})<2:
        finish("HOLD_INSUFFICIENT_MATURE_COHORT",{});return
    assert max(date(x["deadline"]) for x in train)<min(date(x["landmark"]) for x in test)
    for x in train+test:
        reviews,source=read(f"repos/{REPO}/pulls/{x['n']}/reviews?per_page=100",f"reviews-{x['n']}.json")
        assert isinstance(reviews,list)
        # A full page is potentially truncated, and timestamps may be missing.
        before=[r for r in reviews if r.get("submitted_at") and date(x["created"])<=date(r["submitted_at"])<=date(x["landmark"])]
        unknown=len(reviews)==100 or any(not r.get("submitted_at") and r.get("state")!="PENDING" for r in reviews)
        x["review_seen"]=None if unknown else int(bool(before))
        x["review_source"]=source
        x["timestamp_gate"]=attest(x,x["source"])
        # Recompute label separately, not a claim of independent causal truth.
        assert x["y"]==int(x["merged_raw"] is not None and date(x["merged_raw"])<=date(x["deadline"]))
    if any(x["review_seen"] is None for x in train+test):
        finish("HOLD_UNKNOWN_REVIEW_COVERAGE",{"rows":train+test});return
    base=(sum(x["y"] for x in train)+1)/(len(train)+2)
    midpoint=sorted(x["n"] for x in train)[len(train)//2]
    funcs={"number_only":lambda x:int(x["n"]>=midpoint),
           "author_history":lambda x:x["author"],
           "review_timing":lambda x:x["review_seen"],
           "combined":lambda x:(x["author"],x["review_seen"])}
    # Fixed shrinkage, no fitting or choosing using test labels.
    def estimate(fn,x):
        group=[z for z in train if fn(z)==fn(x)]
        return (sum(z["y"] for z in group)+8*base)/(len(group)+8)
    forecasts=[{"n":x["n"],"empirical":base,**{k:estimate(fn,x) for k,fn in funcs.items()}} for x in test]
    scores={k:sum((p[k]-x["y"])**2 for p,x in zip(forecasts,test))/len(test) for k in ("empirical",*funcs)}
    per_class={str(y):{k:sum((p[k]-y)**2 for p,x in zip(forecasts,test) if x["y"]==y)/sum(x["y"]==y for x in test) for k in scores} for y in (0,1)}
    gains={k:scores["empirical"]-scores[k] for k in funcs}
    finish("OBSERVED_RETROSPECTIVE_FEATURE_COMPARISON",{"rows":train+test,"forecasts":forecasts,"scores":scores,"per_class":per_class,"gains_vs_empirical":gains,"train_positive":sum(x["y"] for x in train),"test_positive":sum(x["y"] for x in test),"prediction_scope":"historical reconstruction only; mutable review availability, selection excludes early merges, no independent exam","feature_admission":False})
if __name__=="__main__":main()
